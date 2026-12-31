"""Member pages: one page and one rule set for everyone, nothing at all while the flag is off.

The roster, the taxonomy and the phrase pages in these tests are the committed ones wherever the claim is
about them (docs/37 rule 2). Statements are built here, on each member's own listed site.
"""
from __future__ import annotations

import contextlib
import hashlib
import html
import io
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import (attribution, build, config, denominators, deterministic, member_pages as mp,  # noqa: E402
                      member_site as ms, normalize, site, util)

AS_OF = "2026-12-29"
ROSTER = denominators.load_roster()
OFFICES = ROSTER["offices"]
MEMBERS = mp.members_since_epoch(ROSTER, AS_OF)
PHRASE, LONGER = "lower grocery prices for families", "we need lower grocery prices for families"
D_HOUSE, R_HOUSE, R_SENATE = "K000400", "C001129", "C001035"      # Kamlager-Dove, Mike Collins, Susan Collins


def site_on(bio: str, day: str) -> str:
    return denominators.active_interval(OFFICES[bio], day)["official_url"]


def rel(bio, day, text="Nothing in particular today.", *, host=None, n=0, joint=None, syndicated=False,
        title="Release", roster=None):
    seat = denominators.active_interval((roster or OFFICES).get(bio) or {}, day) or {}
    url = f"{(host or site_on(bio, day)).rstrip('/')}/news/{day}-{n}"
    return {"id": util.statement_id(url, text), "lane": 1, "url": url, "title": title, "text": text,
            "published_at": day, "joint_group": joint, "syndicated": syndicated,
            "member": {"bioguide": bio, "party": config.PARTY_NORMALIZE.get((seat.get("party") or "").lower())}}


def entry(first="2025-06-02", peak="2025-06-09", party="D"):
    row = {party: 4, f"families_{party}": 4}
    return {"first_seen": {"date": first, "bioguide": None, "tie": []}, "daily": {first: row, peak: row}}


def older(phrases, **used) -> dict:
    """The older-release file, with every phrase checked and none found unless named in `used`."""
    return {"before": "2025-01-01", "releases": 100, "by_year": {"2001": 5, "2024": 95},
            "phrases": {**{mp._fold(p): [] for p in phrases}, **used}}


def world(statements, phrases=None, *, as_of=AS_OF, roster=None, taxonomy=None, prior=None):
    """(index, records) for these statements, with a phrase page on disk for each phrase."""
    phrases = {PHRASE: entry()} if phrases is None else phrases
    prior = older(phrases) if prior is None else prior
    with tempfile.TemporaryDirectory() as tmp:
        for ngram in phrases:
            util.write_json(Path(tmp) / f"{build.phrase_slug(ngram)}.json",
                            {"ngram": ngram, "slug": build.phrase_slug(ngram)})
        return mp.build_records(statements, phrases, as_of=as_of, phrases_dir=Path(tmp),
                                roster_table=roster or ROSTER, taxonomy=taxonomy, prior=prior)


def html_of(index, record, slugs=None):
    slugs = {build.phrase_slug(PHRASE), build.phrase_slug(LONGER)} if slugs is None else slugs
    return ms.member_body(record, index, slugs, site._safe_http_url)


def text_of(markup: str) -> str:
    markup = re.sub(r"(?s)<(style|script)\b.*?</\1>", " ", markup)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup))


def headings(markup: str) -> list[str]:
    return re.findall(r"<h2[^>]*>(.*?)</h2>", markup)


@contextlib.contextmanager
def flag(value: bool):
    saved = config.FEATURES["member_pages"]
    config.FEATURES["member_pages"] = value
    try:
        yield
    finally:
        config.FEATURES["member_pages"] = saved


# --- off means off ---------------------------------------------------------------------------------
def test_the_flag_ships_off():
    assert config.FEATURES["member_pages"] is False


def _render(derived_extra=None) -> dict[str, str]:
    """{path: hash} of a whole site render from a one-day tree, plus any extra derived files."""
    with tempfile.TemporaryDirectory() as tmp:
        derived, out = Path(tmp) / "derived", Path(tmp) / "public"
        util.write_json(derived / "days" / "2026-12-28.json", {
            "day": "2026-12-28", "schema_version": 1, "top_synchronized": [],
            "daily_lines": {p: {"composite": "A line.", "generator": "deterministic", "talking_points": []}
                            for p in ("D", "R")}})
        for name, value in (derived_extra or {}).items():
            util.write_json(derived / name, value, indent=None)
        saved = (site.DERIVED, site.OUT, config.DERIVED)
        try:
            site.DERIVED, site.OUT, config.DERIVED = derived, out, derived
            with contextlib.redirect_stdout(io.StringIO()):
                site.build_site()
        finally:
            site.DERIVED, site.OUT, config.DERIVED = saved
        return {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in out.rglob("*") if p.is_file()}


def _member_files():
    index, records = world([rel(D_HOUSE, "2025-06-02", f"Today {PHRASE} now.")])
    return {"members/index.json": index, **{f"members/{b}.json": r for b, r in records.items()}}


def test_off_the_site_is_byte_identical_even_when_the_data_exists():
    clock = re.compile(r"^(status|api|data)/")            # these pages print the time of the render
    keep = lambda tree: {k: v for k, v in tree.items() if not clock.match(k)}  # noqa: E731
    bare, with_data = _render(), _render(_member_files())
    assert set(bare) == set(with_data) and not any(p.startswith("members") for p in with_data)
    assert keep(bare) == keep(with_data)
    with flag(True):
        assert "members/index.html" not in _render()       # on, with no data yet: renders, and links nothing
        nav_ready = _render(_member_files())
    assert "members/index.html" in nav_ready and f"members/{D_HOUSE}.html" in nav_ready
    assert nav_ready["index.html"] != bare["index.html"] and nav_ready["sitemap.xml"] != bare["sitemap.xml"]


def _deterministic_run(tmp: Path) -> list[str]:
    raw = [{"url": f"{site_on(D_HOUSE, '2025-06-02')}/a", "title": "t", "text": "A short release.",
            "date": "2025-06-02", "member": {"bioguide_id": D_HOUSE, "party": "D", "state": "CA", "chamber": "house"}}]
    saved = (config.DERIVED, config.STATE)
    try:
        config.DERIVED, config.STATE = tmp / "derived", tmp / "state"
        with contextlib.redirect_stdout(io.StringIO()):
            deterministic.run(raw, run_id="t", product_day=AS_OF, generated_at="2026-12-30T00:00:00Z")
    finally:
        config.DERIVED, config.STATE = saved
    return sorted(p.relative_to(tmp).as_posix() for p in tmp.rglob("*") if p.is_file())


def test_off_the_daily_run_never_calls_the_builder_and_on_a_crash_costs_only_these_pages():
    calls = []

    def boom(*_a, **_k):
        calls.append(1)
        raise RuntimeError("defect")
    saved, mp.refresh = mp.refresh, boom
    try:
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            off = _deterministic_run(Path(a))
            assert calls == [] and not any("members/" in p for p in off)
            with flag(True):
                assert _deterministic_run(Path(b)) == off and calls == [1]
    finally:
        mp.refresh = saved


# --- one instrument --------------------------------------------------------------------------------
def _busy(bio, roster=None):
    days = ["2025-06-02", "2025-06-10", "2025-07-01"]
    return [rel(bio, d, f"I said {PHRASE} on the border.", n=i, roster=roster) for i, d in enumerate(days)]


def test_swapping_the_party_labels_changes_nothing_but_the_labels():
    swap = {"Democrat": "Republican", "Republican": "Democrat"}
    other = json.loads(json.dumps(ROSTER))
    for row in other["offices"].values():
        for iv in row["intervals"]:
            iv["party"] = swap.get(iv["party"], iv["party"])
    index, records = world(_busy(D_HOUSE) + _busy(R_HOUSE))
    index2, records2 = world(_busy(D_HOUSE, other["offices"]) + _busy(R_HOUSE, other["offices"]),
                             {PHRASE: entry(party="R")}, roster=other)

    def relabel(markup):
        for a, b in (("Democrat", "Republican"), ('pill D"', 'pill R"')):
            markup = markup.replace(a, "\0").replace(b, a).replace("\0", b)
        return markup
    for bio in (D_HOUSE, R_HOUSE, "S000033"):
        assert records[bio]["repeated"] or bio == "S000033"
        assert relabel(html_of(index, records[bio])) == html_of(index2, records2[bio])


def test_every_member_gets_the_same_sections_in_the_same_order():
    index, records = world(_busy(D_HOUSE) + _busy(R_HOUSE))
    assert len(records) > 550
    shapes = {tuple(headings(html_of(index, r))) for r in records.values()}
    assert len(shapes) == 1 and len(next(iter(shapes))) == 6
    assert {r["seats"][-1]["party"] for r in records.values()} == {"D", "R", "I"}


def test_no_code_here_reads_a_party_to_decide():
    for module in (mp, ms):
        source = Path(module.__file__).read_text(encoding="utf-8")
        assert not re.search(r"party[\"'\]]*\s*(==|!=)|COMPOSITE_PARTIES", source), module.__name__


# --- whose release ---------------------------------------------------------------------------------
def test_every_shared_surname_keeps_its_releases_apart():
    """Each member of a surname group gets one release on their own site and one from every namesake's."""
    groups: dict[str, list[str]] = {}
    for bio in MEMBERS:
        key = mp.sort_key(OFFICES[bio]["name"], mp.official_site(OFFICES[bio], AS_OF)).split(",")[0]
        groups.setdefault(key, []).append(bio)
    groups = {k: v for k, v in groups.items() if len(v) > 1}
    assert {"collins", "kennedy", "grijalva", "scott", "johnson"} <= set(groups) and len(groups) > 25
    rows, mine, foreign = [], {}, {}
    for bios in groups.values():
        for bio in bios:
            seat = max(iv["start"] for iv in OFFICES[bio]["intervals"] if iv["start"] <= AS_OF)
            day = max(seat, "2025-01-03")
            if not denominators.active_interval(OFFICES[bio], day) or not site_on(bio, day):
                continue
            rows.append(rel(bio, day, n=1))
            mine[bio] = 1
            for namesake in bios:
                if namesake != bio:
                    rows.append(rel(namesake, day, host=site_on(bio, day), n=f"for-{namesake}"))
                    foreign[namesake] = foreign.get(namesake, 0) + 1
    _index, records = world(rows)
    assert len(mine) > 60
    for bio in set(mine) | set(foreign):
        held = records[bio]["held"]
        assert (held["total"], held["other_site"]) == (mine.get(bio, 0), foreign.get(bio, 0)), bio


def test_a_successor_does_not_inherit_the_earlier_members_release():
    """grijalva.house.gov passed from one Grijalva to the other. A real release of 2025-01-03 is filed
    under the later member, who took office on 2025-11-12."""
    host = site_on("G000606", "2026-01-05")
    _index, records = world([rel("G000606", "2025-01-03", host=host), rel("G000606", "2026-01-05", host=host)])
    assert records["G000606"]["held"]["total"] == 1 and records["G000606"]["held"]["other_site"] == 1


def test_the_real_collins_and_kennedy_records_land_on_the_right_page():
    fixture = json.loads((Path(__file__).parent / "fixtures" / "same_surname_releases.json").read_text(encoding="utf-8"))
    statements = normalize.normalize_records(fixture["records"], run_id="t", roster={})
    _index, records = world(statements)
    index = attribution.build_index(ROSTER)
    for s in statements:
        owners = {o for _a, _b, o, _iv in index["sites"].get(attribution._host(s["url"]), [])}
        for bio in MEMBERS:
            linked = records[bio]["held"]["total"] and s["member"]["bioguide"] == bio
            assert not linked or bio in owners
    assert records["C001035"]["held"]["total"] and not records["C001129"]["held"]["other_site"]


def test_an_unlisted_site_is_counted_and_credited_to_nobody():
    index, records = world([rel(D_HOUSE, "2025-06-02", host="https://example.house.gov"),
                            rel(None, "2025-06-02", host="https://speaker.gov")])
    held = records[D_HOUSE]["held"]
    assert (held["total"], held["unlisted_site"]) == (0, 1)
    assert index["unnamed"] == {"releases": 1, "sites": {"speaker.gov": 1}}
    assert "1, not credited to this member" in text_of(html_of(index, records[D_HOUSE]))
    assert "speaker.gov (1)" in ms.index_body(index)


# --- seats -----------------------------------------------------------------------------------------
def _seat(record, month):
    return next(row[3] for row in record["months"] if row[0] == month)


def test_a_party_change_and_a_chamber_change_show_the_roster_dates():
    index, records = world([])
    kiley, hern, banks = (text_of(html_of(index, records[b])) for b in ("K000401", "H001082", "B001299"))
    assert "2023-01-03 2026-03-09 House, California, district 3 Republican" in kiley
    assert "2026-03-09 2027-01-03 House, California, district 3 Independent" in kiley
    assert "2026-11-30 House, Oklahoma, district 1 Republican" in hern
    assert "2026-11-30 2027-01-03 Senate, Oklahoma Republican" in hern
    assert "2025-01-03 2031-01-03 Senate, Indiana Republican" in banks
    assert {_seat(records[b], "2026-03") for b in ("K000401", "H001082", "B001299")} == {"in"}


def test_a_start_the_roster_may_have_cut_off_is_never_printed():
    """The roster drops terms that ended before 2001, so it starts Chuck Grassley's service on 1999-01-06."""
    index, records = world([])
    cut = {bio for bio, held in MEMBERS.items() if any(s["start"] < "2001-01-01" for s in held)}
    assert {"G000386", "S000033", "M000934"} <= cut and len(cut) > 40
    for bio in MEMBERS:
        page = text_of(html_of(index, records[bio]))
        assert (" before 2001 " in page.split("What we hold")[0]) == (bio in cut), bio
        assert not re.search(r"\b(19\d\d|2000)-\d\d-\d\d\b", page + json.dumps(records[bio])), bio
    assert "before 2001 2029-01-03 Senate, Iowa Republican" in text_of(html_of(index, records["G000386"]))


def test_a_member_with_nothing_held_gets_the_same_page_and_no_claim_of_silence():
    index, records = world([])
    page = text_of(html_of(index, records["G000596"]))                # left 2026-01-05
    assert "We hold no releases from this member." in page and "Left this seat on 2026-01-05" in page
    assert "Months in office with none held Jan 2025 to Jan 2026" in page
    assert "cannot say whether the office posted nothing" in page
    assert (_seat(records["G000596"], "2025-12"), _seat(records["G000596"], "2026-01"),
            _seat(records["G000596"], "2026-02")) == ("in", "part", "out")


def test_a_member_with_no_listed_site_says_releases_may_be_missing():
    index, records = world([])
    assert not records["T000493"]["site"]
    assert "lists no official site for this member yet" in text_of(html_of(index, records["T000493"]))


def test_the_120th_congress_stale_roster_claims_nothing_and_a_refreshed_one_adds_the_newcomer():
    index, records = world([], as_of="2027-02-10")
    assert "2027-01-02" in ms.index_body(index) and "not confirmed" in ms.index_body(index)
    for record in records.values():
        assert _seat(record, "2027-01") == _seat(record, "2027-02") == "unknown"
    gaps = text_of(html_of(index, records["G000596"])) + text_of(html_of(index, records[D_HOUSE]))
    assert "2027" not in "".join(re.findall(r"none held (.*?) A month", gaps))

    fresh = json.loads(json.dumps(ROSTER))
    fresh["provenance"].update(retrieved_at="2027-01-20T00:00:00Z", valid_through="2029-01-02")
    seat = {"chamber": "House", "district": 2, "start": "2027-01-03", "end_exclusive": "2029-01-03", "state": "OH",
            "official_url": "https://newcomer.house.gov", "party": "Republican", "voting_status": "voting"}
    fresh["offices"]["N000999"] = {"name": "Pat Newcomer", "intervals": [seat]}
    for bio in ("K000400", "C001129"):
        fresh["offices"][bio]["intervals"].append({**seat, "official_url": site_on(bio, "2026-06-01")})
    assert "N000999" not in world([], roster=fresh)[1]                 # not before the seat begins
    index, records = world([], as_of="2027-02-10", roster=fresh)
    page = text_of(html_of(index, records["N000999"]))
    assert "In office on 2027-02-10" in page and "none held Jan 2027 to Feb 2027" in page
    assert (_seat(records["N000999"], "2026-12"), _seat(records["N000999"], "2027-02")) == ("out", "in")
    assert "Pat Newcomer" in ms.index_body(index)


# --- phrases ---------------------------------------------------------------------------------------
def test_repeats_need_three_days_of_the_offices_own_releases():
    same_day = [rel(D_HOUSE, "2025-06-02", f"{PHRASE} {i}", n=i) for i in range(5)]
    two_days = same_day + [rel(D_HOUSE, "2025-06-03", PHRASE)]
    assert world(two_days)[1][D_HOUSE]["repeated"] == []
    for extra in (rel(D_HOUSE, "2025-06-04", PHRASE, joint="joint:x"), rel(D_HOUSE, "2025-06-04", PHRASE, syndicated=True)):
        assert world([*two_days, extra])[1][D_HOUSE]["repeated"] == []
    index, records = world([*two_days, rel(D_HOUSE, "2025-06-04", PHRASE)])
    (row,) = records[D_HOUSE]["repeated"]
    assert (row["releases"], row["days"], row["first"], row["last"]) == (7, 3, "2025-06-02", "2025-06-04")
    assert [link[0] for link in row["links"]] == ["2025-06-02", "2025-06-03", "2025-06-04"]
    assert "7 releases on 3 days" in text_of(html_of(index, records[D_HOUSE]))
    assert mp.REPEAT_MIN_DAYS == index["repeat_min_days"] == 3


def test_a_shorter_phrase_folds_only_when_its_releases_are_the_same():
    phrases = {PHRASE: entry(), LONGER: entry()}
    rows = [rel(R_HOUSE, d, f"Now {LONGER} today.") for d in ("2025-06-02", "2025-06-10", "2025-07-01")]
    assert [r["p"] for r in world(rows, phrases)[1][R_HOUSE]["repeated"]] == [LONGER]
    rows.append(rel(R_HOUSE, "2025-08-01", f"Now {PHRASE} today."))
    assert [r["p"] for r in world(rows, phrases)[1][R_HOUSE]["repeated"]] == sorted([PHRASE, LONGER])


def test_only_eligible_phrases_that_have_a_page_and_are_still_tracked_are_used():
    phrases = {PHRASE: entry(), "for the 120th congress": entry(), "house committee on ways and means": entry()}
    index, _records = world([], phrases)
    assert index["phrase_pool"] == {"pages": 3, "not_a_message": 2, "used": 1}
    with tempfile.TemporaryDirectory() as tmp:
        util.write_json(Path(tmp) / "x.json", {"ngram": PHRASE, "slug": "x"})
        assert mp.phrase_pool({}, Path(tmp), AS_OF) == ({}, {"pages": 1, "left_ledger": 1, "used": 0})


def test_number_fragments_are_left_out_and_articles_do_not_set_the_order():
    assert mp.is_number_fragment("1 4 billion") and mp.is_number_fragment("of 9 11")
    assert not mp.is_number_fragment("4 million in federal funding") and not mp.is_number_fragment("cost of living")
    index, _records = world([], {"000 in federal": entry(), "morgan mcgarvey ky-03": entry(), PHRASE: entry()})
    assert index["phrase_pool"] == {"pages": 3, "number_fragment": 1, "signature_line": 1, "used": 1}
    assert sorted(["the zebra", "a yak", "border"], key=mp.alphabetical) == ["border", "a yak", "the zebra"]


def test_first_uses_from_one_release_are_one_item_and_every_phrase_is_counted():
    phrases = {f"lower {word} prices now": entry() for word in ("beef", "drug", "egg", "fuel", "rent")}
    index, records = world([rel(D_HOUSE, "2025-01-05"), rel(D_HOUSE, "2025-06-02", ". ".join(phrases))], phrases)
    page = html_of(index, records[D_HOUSE])
    section = page[page.index("first on record in their releases"):page.index("<h2>Topics")]
    assert "5 phrases, oldest first" in section and "2 more phrases from this release" in section
    assert section.count("<li>") == 1 and all(p in section for p in phrases)


def test_first_use_is_checked_against_every_release():
    first = rel(D_HOUSE, "2025-06-02", PHRASE)
    index, records = world([first, rel(R_HOUSE, "2025-06-05", PHRASE)])
    assert [r["offices"] for r in records[D_HOUSE]["firsts"]] == [1] and records[R_HOUSE]["firsts"] == []
    # An earlier release contradicts the page's date, whoever published it, reprints and unnamed ones too.
    for earlier in (rel(R_HOUSE, "2025-05-01", PHRASE), rel(R_HOUSE, "2025-05-01", PHRASE, syndicated=True),
                    rel(None, "2025-05-01", PHRASE, host="https://speaker.gov")):
        index, records = world([first, earlier])
        assert not any(r["firsts"] for r in records.values())
        assert index["first_uses"] == {"phrases": 1, "date_disagrees": 1}
    # An unnamed release on the first day leaves nobody who can be called first.
    index, records = world([first, rel(None, "2025-06-02", PHRASE, host="https://speaker.gov")])
    assert not any(r["firsts"] for r in records.values()) and index["first_uses"]["source_unclear"] == 1


def test_a_first_use_has_to_survive_the_hyphenated_spelling():
    """Real case: "benefit cost shift" (2026-11-24) had been in a release of 2026-05-21 as "benefit cost-shift"."""
    plain, hyphen = "the benefit cost shift", "the benefit cost-shift"
    for page_phrase, earlier in ((plain, hyphen), (hyphen, plain)):
        rows = [rel(D_HOUSE, "2025-06-02", f"Stop {page_phrase} now."), rel(R_HOUSE, "2025-05-01", f"On {earlier} today.")]
        index, records = world(rows, {page_phrase: entry()})
        assert not any(r["firsts"] for r in records.values()) and index["first_uses"]["date_disagrees"] == 1
        # On the same day the other spelling makes it a shared first day, and repeats keep one spelling.
        rows[1] = rel(R_HOUSE, "2025-06-02", f"On {earlier} today.")
        _index, records = world(rows, {page_phrase: entry()})
        assert [r["offices"] for b in (D_HOUSE, R_HOUSE) for r in records[b]["firsts"]] == [2, 2]


def test_a_shared_first_day_is_shared_and_a_joint_release_is_labelled():
    rows = [rel(D_HOUSE, "2025-06-02", PHRASE, joint="joint:x"), rel(R_HOUSE, "2025-06-02", PHRASE, joint="joint:x"),
            rel(R_SENATE, "2025-06-02", PHRASE)]
    index, records = world(rows, {PHRASE: entry()})
    index["archive_start"] = "2025-01-01"
    for bio in (D_HOUSE, R_HOUSE, R_SENATE):
        assert records[bio]["firsts"][0]["offices"] == 3
        page = text_of(html_of(index, records[bio]))
        assert "Shared first day: 2 other offices used it too" in page
        assert ("In a joint release" in page) == (bio != R_SENATE)


def test_a_phrase_in_any_older_release_is_nobodys_first_use():
    rows = [rel(D_HOUSE, "2025-06-02", PHRASE)]
    index, records = world(rows)
    page = text_of(html_of(index, records[D_HOUSE]))
    assert len(records[D_HOUSE]["firsts"]) == 1
    assert "Earliest in the releases we hold, which go back to 2001" in page and "not proof that the phrase began" in page
    assert "we hold nothing from some offices" in page and "5 are from before 2013" in page
    index, records = world(rows, prior=older([PHRASE], **{PHRASE: ["2009-03-02", 4]}))
    assert not records[D_HOUSE]["firsts"] and index["first_uses"] == {"phrases": 1, "in_an_older_release": 1}
    assert "None. No phrase on our list has its earliest use" in text_of(html_of(index, records[D_HOUSE]))


def test_a_phrase_never_checked_against_older_releases_claims_nothing():
    rows = [rel(D_HOUSE, "2025-06-02", PHRASE)]
    for prior in (older([]), {"phrases": {}}):
        index, records = world(rows, prior=prior)
        assert not records[D_HOUSE]["firsts"] and index["first_uses"]["not_checked_in_older_releases"] == 1
    assert "We could not check older releases" in text_of(html_of(index, records[D_HOUSE]))


def test_the_scan_of_older_releases_reads_every_spelling_the_headline_and_the_end():
    scan, empty = mp.HyphenBlind([PHRASE, "hell-bent on cuts"]), {"title": "", "text": ""}
    assert scan.carried({**empty, "text": f"We want {PHRASE}."}) == {PHRASE}
    assert scan.carried({**empty, "text": "We want lower grocery-prices for families."}) == {PHRASE}
    assert scan.carried({**empty, "text": "They are hell bent on cuts."}) == {"hell-bent on cuts"}
    assert scan.carried({**empty, "title": PHRASE.upper()}) == {PHRASE}
    assert scan.carried({"title": None, "text": f"Short.\n###\nAttached: {PHRASE}"}) == {PHRASE}
    assert scan.carried({"title": None, "text": None}) == set()
    # The same reading guards the current releases: a headline from another office shares the first day.
    rows = [rel(D_HOUSE, "2025-06-02", PHRASE), rel(R_HOUSE, "2025-06-02", title=PHRASE)]
    assert world(rows)[1][D_HOUSE]["firsts"][0]["offices"] == 2


def test_the_committed_older_release_file_holds_keys_dates_and_counts_only():
    prior = util.read_json(mp.PRIOR_USE_FILE)
    assert set(prior) == {"schema_version", "before", "releases", "undated", "by_year", "phrases"}
    assert prior["before"] == mp.ARCHIVE_START and prior["releases"] == sum(prior["by_year"].values()) > 600_000
    pages = {mp._fold(p) for p in build.existing_phrase_pages(config.DERIVED / "phrases").values()}
    assert len(pages & set(prior["phrases"])) > 2_000
    for phrase, use in prior["phrases"].items():
        assert use == [] or (len(use) == 2 and use[0] < mp.ARCHIVE_START and use[1] >= 1), phrase
    raw = mp.PRIOR_USE_FILE.read_text(encoding="utf-8")
    assert "http" not in raw and ":/" not in raw and "onscript-data" not in raw


def test_joint_releases_and_reprints_are_counted_and_labelled():
    rows = [rel(D_HOUSE, "2025-06-02", n=1), rel(D_HOUSE, "2025-06-02", "Two", joint="cosign:x", n=2),
            rel(D_HOUSE, "2025-06-03", "Three", syndicated=True)]
    index, records = world(rows)
    held = records[D_HOUSE]["held"]
    assert (held["total"], held["joint"], held["syndicated"], held["own_words"]) == (3, 1, 1, 1)
    assert next(r for r in records[D_HOUSE]["months"] if r[0] == "2025-06")[1:3] == [3, 1]
    assert "Joint releases 1 of the 3" in text_of(html_of(index, records[D_HOUSE]))
    assert "How many of 2 releases" in text_of(html_of(index, records[D_HOUSE]))


# --- topics ----------------------------------------------------------------------------------------
def test_topics_need_whole_words_and_keep_the_published_order():
    match = mp.TopicMatcher(util.read_json(config.TAXONOMY_FILE))
    assert match.hits("He said the current heroes sent an important message from Beiruti toilets") == set()
    assert match.hits("AI, tariffs and China's rents") == {"tech_ai", "trade_tariffs", "china", "housing"}
    assert match.hits("The Second Amendment. Pro-life. Cost of living.") == {"guns", "abortion", "economy_inflation"}
    index, records = world([rel(R_SENATE, "2025-06-02", "Border border border. Gaza.")])
    published = [t["id"] for t in util.read_json(config.TAXONOMY_FILE)["topics"]
                 if t["seeds"] and t["id"] not in mp.EXCLUDED_TOPICS]
    for record in records.values():
        assert [t for t, _n in record["topics"]] == published
    assert {t: n for t, n in records[R_SENATE]["topics"] if n} == {"immigration": 1, "israel_gaza": 1}
    page = text_of(html_of(index, records[R_SENATE]))
    assert "border, immigration, migrant" in page and "Do not compare two topics" in page
    assert all(f"“{t['label']}” is left out for every member" in html.unescape(page)
               for t in index["topics_left_out"]) and len(index["topics_left_out"]) == len(mp.EXCLUDED_TOPICS)


# --- privacy and escaping --------------------------------------------------------------------------
def test_a_release_with_a_masked_name_is_never_linked_and_its_name_never_written():
    days = ["2025-06-02", "2025-06-10", "2025-07-01"]
    masked = [rel(D_HOUSE, d, f"{PHRASE} said <private-individual-0123abcd>.", n=i) for i, d in enumerate(days)]
    index, records = world(masked)
    assert [link[1] for link in records[D_HOUSE]["repeated"][0]["links"]] == ["", "", ""]
    assert records[D_HOUSE]["firsts"][0]["link"] == ["2025-06-02", ""]
    page = html_of(index, records[D_HOUSE])
    assert page.count("link withheld for privacy") == 4 and "private-individual" not in page
    assert "private-individual" not in json.dumps(records)
    # A day that can be linked is used before one that cannot.
    _index, records = world([*masked, rel(D_HOUSE, "2025-06-11", PHRASE)])
    assert sum(bool(link[1]) for link in records[D_HOUSE]["repeated"][0]["links"]) == 1
    withheld = rel(D_HOUSE, "2025-06-02", PHRASE)
    withheld["url"] = f"{site_on(D_HOUSE, '2025-06-02')}/withheld-0123456789abcdef"
    assert world([withheld])[1][D_HOUSE]["firsts"][0]["link"] == ["2025-06-02", ""]


def test_a_suppressed_phrase_reaches_neither_the_data_nor_the_page():
    from _suite import SUITE_FORMS
    named = f"justice for {SUITE_FORMS[0]} and family"
    rows = [rel(D_HOUSE, d, named) for d in ("2025-06-02", "2025-06-10", "2025-07-01")]
    from pipeline import privacy
    saved = privacy.is_suppressed
    privacy.is_suppressed = lambda text: SUITE_FORMS[0] in str(text)       # holds with or without the real salt
    try:
        index, records = world(rows, {named: entry()})
        assert index["phrase_pool"]["used"] == 0 and SUITE_FORMS[0] not in json.dumps([index, records])
        row = {"p": named, "slug": "x", "releases": 3, "days": 3, "first": "a", "last": "b", "links": []}
        records[D_HOUSE].update(repeated=[row], firsts=[{"p": named, "slug": "x", "offices": 1, "joint": False,
                                                         "link": ["2025-06-02", ""]}])
        assert SUITE_FORMS[0] not in html_of(index, records[D_HOUSE])
    finally:
        privacy.is_suppressed = saved


def test_an_unarmed_gate_writes_nothing():
    from pipeline import privacy
    saved = privacy.is_suppressed

    def closed(_text):
        raise privacy.PrivacyGateError("no salt")
    privacy.is_suppressed = closed
    try:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                mp.refresh([rel(D_HOUSE, "2025-06-02")], {}, as_of=AS_OF, out_dir=Path(tmp))
                raise AssertionError("the builder ran without the gate")
            except privacy.PrivacyGateError:
                assert list(Path(tmp).rglob("*.json")) == []
    finally:
        privacy.is_suppressed = saved


def test_hostile_text_is_escaped_and_a_bad_scheme_is_never_a_link():
    index, records = world(_busy(D_HOUSE))
    record, bad = json.loads(json.dumps(records[D_HOUSE])), '"><script>alert(1)</script>'
    record.update(name=bad, site="javascript:alert(1)")
    record["repeated"][0].update(p=bad, slug=bad, links=[["2025-06-02", "javascript:alert(1)"],
                                                         ["2025-06-03", 'https://x.gov/"onclick="y']])
    page = html_of(index, record, {bad})
    assert "<script" not in page and "javascript:" not in page and '"onclick="' not in page
    index["members"][0].update(name=bad, state=bad)
    assert ms.index_body(index).count("<script") == 1


# --- words, list and cadence -----------------------------------------------------------------------
def test_the_page_words_hold_no_verdict_and_no_long_dash():
    index, records = world(_busy(D_HOUSE) + _busy("S000033"), {PHRASE: entry()})
    pages = [ms.index_body(index), *(html_of(index, records[b]) for b in (D_HOUSE, "S000033", "G000596", "T000493", "K000401"))]
    for page in pages:
        words = text_of(page)
        assert not re.search(r"(?i)\b(scor\w*|rank\w*|most|flip\w*|percent\w*|top|on-script|leader\w*)\b",
                             words.replace("The top of each chart", "")), words
        assert ("Topics" not in words or words.count("A release can quote other people") == 2)
        assert "—" not in words and "&mdash;" not in page
        assert "%" not in words


def test_the_list_is_alphabetical_by_family_name_and_carries_no_counts():
    index, _records = world(_busy(D_HOUSE))
    names = [m["name"] for m in index["members"]]
    order = {name: i for i, name in enumerate(names)}
    assert [m["sort"] for m in index["members"]] == sorted(m["sort"] for m in index["members"])
    assert order["Chris Van Hollen"] > order["Mark Takano"] and order["Catherine Cortez Masto"] < order["Mark Kelly"]
    keys = {m["bioguide"]: m["sort"].split(",")[0] for m in index["members"]}
    for bio, family in (("S000185", "scott"), ("C001103", "carter"), ("J000288", "johnson"), ("G000568", "griffith"),
                        ("G000586", "garcia"), ("L000273", "leger fernandez")):
        assert keys[bio] == family, (bio, keys[bio])
    assert set(index["members"][0]) == {"bioguide", "name", "sort", "party", "state", "chamber", "end"}
    listing = re.search(r'(?s)<ul class="mrows" id="mlist">(.*?)</ul>', ms.index_body(index)).group(1)
    assert listing.count("<li") == len(MEMBERS) and "release" not in listing
    assert 'id="mtools" hidden' in ms.index_body(index)                 # without a script: the whole list


def test_refresh_waits_its_turn_answers_a_seat_change_and_rewrites_only_what_changed():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        util.write_json(out / "phrases" / "x.json", {"ngram": PHRASE, "slug": "x"})
        rows, ledger = _busy(D_HOUSE), {PHRASE: entry()}

        def run(rows, day, table=ROSTER):
            return mp.refresh(rows, ledger, as_of=day, out_dir=out, roster_table=table)
        assert run(rows, "2026-12-10") == {"due": True, "members": len(MEMBERS) - 1, "written": len(MEMBERS) - 1}
        assert run([*rows, rel(R_HOUSE, "2026-12-13")], "2026-12-14") == {"due": False}
        # A seat changes hands on 2026-12-15 in the committed roster, before the 28 days are up.
        result = run([*rows, rel(R_HOUSE, "2026-12-15")], "2026-12-15")
        changed = {b for b in MEMBERS if util.read_json(out / "members" / f"{b}.json")["as_of"] == "2026-12-15"}
        ended = {b for b, held in MEMBERS.items() if held[-1]["end"] == "2026-12-15"}
        assert changed == {R_HOUSE, "B000944"} | ended and result["written"] == len(changed) == 3
        assert util.read_json(out / "members" / f"{D_HOUSE}.json")["as_of"] == "2026-12-10"
        assert util.read_json(out / "members" / "index.json")["as_of"] == "2026-12-15"
        assert run(rows, "2026-12-16") == {"due": False}
        assert mp.due("2027-01-12", out, ROSTER)
        # An empty roster file never empties the pages.
        assert mp.refresh(rows, ledger, as_of="2027-02-10", out_dir=out, roster_table={"offices": {}})["members"] == 0
        assert len(util.read_json(out / "members" / "index.json")["members"]) == len(MEMBERS)


def test_the_committed_phrase_pages_yield_a_usable_pool():
    phrases_dir = config.DERIVED / "phrases"
    ledger = {}
    for path in phrases_dir.glob("*.json"):
        page = util.read_json(path, {})
        if path.stem != "top" and not page.get("no_longer_tracked"):
            ledger[page["ngram"]] = {"first_seen": page["first_seen"], "daily": {
                row["day"]: {**{p: row.get(p, 0) for p in "DRI"}, **{f"families_{p}": row.get(p, 0) for p in "DRI"}}
                for row in page["series"]}}
    pool, counts = mp.phrase_pool(ledger, phrases_dir, AS_OF)
    assert counts["pages"] == len(build.existing_phrase_pages(phrases_dir)) and counts["used"] > 1000
    assert all((phrases_dir / f"{row['slug']}.json").exists() for row in pool.values())
    sample = sorted(pool)[::50]
    index = mp.phrase_index(pool)
    for phrase in sample:
        assert phrase in mp.phrases_in(f"Before that, {phrase} and after.", index), phrase
