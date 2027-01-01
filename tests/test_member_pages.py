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
PHRASE, LONGER = "lower grocery prices for families", "lower grocery prices for families in every state"
D_HOUSE, R_HOUSE, R_SENATE = "K000400", "C001129", "C001035"      # Kamlager-Dove, Mike Collins, Susan Collins


def site_on(bio: str, day: str) -> str:
    return denominators.active_interval(OFFICES[bio], day)["official_url"]


OWN = ("Nothing in particular happened today, and this office has written more than twenty words of its own to say so, "
       "which is why these words are here.")


def rel(bio, day, text=OWN, *, host=None, n=0, joint=None, syndicated=False,
        title=None, roster=None):
    seat = denominators.active_interval((roster or OFFICES).get(bio) or {}, day) or {}
    url = f"{(host or site_on(bio, day)).rstrip('/')}/news/{day}-{n}"
    return {"id": util.statement_id(url, text), "lane": 1, "url": url, "title": title or f"Release from {bio}", "text": text,
            "published_at": day, "joint_group": joint, "syndicated": syndicated,
            "member": {"bioguide": bio, "party": config.PARTY_NORMALIZE.get((seat.get("party") or "").lower())}}


def entry(first="2025-06-02", peak="2025-06-09", party="D"):
    row = {party: 4, f"families_{party}": 4}
    return {"first_seen": {"date": first, "bioguide": None, "tie": []}, "daily": {first: row, peak: row}}


def world(statements, phrases=None, *, as_of=AS_OF, roster=None, taxonomy=None):
    """(index, records) for these statements, with a phrase page on disk for each phrase."""
    phrases = {PHRASE: entry()} if phrases is None else phrases
    with tempfile.TemporaryDirectory() as tmp:
        for ngram in phrases:
            util.write_json(Path(tmp) / f"{build.phrase_slug(ngram)}.json",
                            {"ngram": ngram, "slug": build.phrase_slug(ngram)})
        return mp.build_records(statements, phrases, as_of=as_of, phrases_dir=Path(tmp),
                                roster_table=roster or ROSTER, taxonomy=taxonomy)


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


def test_the_builder_runs_after_the_days_manifest_is_written():
    seen = []

    def look(*_a, **_k):
        seen.append(sorted(p.name for p in (config.DERIVED / "manifest").glob("*.json")))
    saved, mp.refresh = mp.refresh, look
    try:
        with tempfile.TemporaryDirectory() as tmp, flag(True):
            _deterministic_run(Path(tmp))
    finally:
        mp.refresh = saved
    assert seen == [["latest.json", "t.json"]]


def test_a_spent_time_budget_writes_nothing():
    with tempfile.TemporaryDirectory() as tmp:
        try:
            mp.refresh(_busy(D_HOUSE), {}, as_of=AS_OF, out_dir=Path(tmp), budget_s=-1)
            raise AssertionError("the budget did not stop the build")
        except TimeoutError:
            assert list(Path(tmp).rglob("*.json")) == []
    assert 0 < mp.TIME_BUDGET_S <= 600


def test_a_failed_render_leaves_no_link_and_no_half_written_section():
    saved = ms.member_body, ms.index_body

    def boom(*_a, **_k):
        raise RuntimeError("defect")
    bare = _render()
    try:
        for name in ("member_body", "index_body"):
            ms.member_body, ms.index_body = saved
            setattr(ms, name, boom)
            with flag(True):
                tree = _render(_member_files())
            assert not any(p.startswith("members/") for p in tree) and tree["index.html"] == bare["index.html"]
    finally:
        ms.member_body, ms.index_body = saved


# --- one instrument --------------------------------------------------------------------------------
def _busy(bio, roster=None):
    days = ["2025-06-02", "2025-06-10", "2025-07-01"]
    return [rel(bio, d, f"This is about {PHRASE} on the border. Item {i}.", n=i, roster=roster, title=f"Release {i}") for i, d in enumerate(days)]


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
    assert len(shapes) == 1 and len(next(iter(shapes))) == 5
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
    assert "1, not counted here. 0 sat on another" in text_of(html_of(index, records[D_HOUSE]))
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
    same_day = [rel(D_HOUSE, "2025-06-02", f"{PHRASE}, {i}", n=i) for i in range(5)]
    two_days = same_day + [rel(D_HOUSE, "2025-06-03", f"Now for {PHRASE}.")]
    assert world(two_days)[1][D_HOUSE]["repeated"] == []
    for extra in (rel(D_HOUSE, "2025-06-04", PHRASE, joint="joint:x"), rel(D_HOUSE, "2025-06-04", PHRASE, syndicated=True)):
        assert world([*two_days, extra])[1][D_HOUSE]["repeated"] == []
    index, records = world([*two_days, rel(D_HOUSE, "2025-06-04", PHRASE)])
    (row,) = records[D_HOUSE]["repeated"]
    assert (row["releases"], row["days"], row["first"], row["last"]) == (7, 3, "2025-06-02", "2025-06-04")
    assert [link[0] for link in row["links"]] == ["2025-06-02", "2025-06-03", "2025-06-04"]
    assert "7 releases on 3 days" in text_of(html_of(index, records[D_HOUSE]))
    assert mp.REPEAT_MIN_DAYS == index["repeat_min_days"] == 3


def test_only_eligible_phrases_that_have_a_page_and_are_still_tracked_are_used():
    phrases = {PHRASE: entry(), "for the 120th congress": entry(), "house committee on ways and means": entry(),
               "the full bill text": entry(), "of nvidia chips": entry(), "earlier this month": entry()}
    index, _records = world([], phrases)
    assert index["phrase_pool"] == {"pages": 6, "not_a_message": 1, "about_the_release": 2, "not_whole": 2,
                                     "used": 1, "repeated_but_not_whole": 0}
    with tempfile.TemporaryDirectory() as tmp:
        util.write_json(Path(tmp) / "x.json", {"ngram": PHRASE, "slug": "x"})
        assert mp.phrase_pool({}, Path(tmp), AS_OF) == ({}, {"pages": 1, "left_ledger": 1, "used": 0})


def test_number_fragments_are_left_out_and_articles_do_not_set_the_order():
    assert mp.is_number_fragment("1 4 billion") and mp.is_number_fragment("of 9 11")
    assert not mp.is_number_fragment("4 million in federal funding") and not mp.is_number_fragment("cost of living")
    index, _records = world([], {"000 in federal": entry(), "morgan mcgarvey ky-03": entry(), PHRASE: entry()})
    assert index["phrase_pool"] == {"pages": 3, "number_fragment": 1, "signature_line": 1, "used": 1,
                                     "repeated_but_not_whole": 0}
    assert sorted(["the zebra", "a yak", "border"], key=mp.alphabetical) == ["border", "a yak", "the zebra"]


def test_joint_releases_and_reprints_are_counted_and_labelled():
    rows = [rel(D_HOUSE, "2025-06-02", n=1), rel(D_HOUSE, "2025-06-02", f"Two. {OWN}", joint="cosign:x", n=2),
            rel(D_HOUSE, "2025-06-03", f"Three. {OWN}", syndicated=True)]
    index, records = world(rows)
    held = records[D_HOUSE]["held"]
    assert (held["total"], held["joint"], held["syndicated"], held["headline_only"]) == (3, 1, 1, 0)
    assert next(r for r in records[D_HOUSE]["months"] if r[0] == "2025-06")[1:3] == [3, 1]
    assert "Joint releases 1. The same or nearly" in text_of(html_of(index, records[D_HOUSE]))
    assert "How many of 2 releases" in text_of(html_of(index, records[D_HOUSE]))


# --- what counts as the release's own text ---------------------------------------------------------
BOX = "Know Your Immigration Rights\n\nYou do not have to open your door to immigration officers without a warrant signed by a judge."


def _held(records, bio=D_HOUSE):
    return records[bio]["held"]


def test_one_body_under_two_headlines_is_counted_by_its_headline_only():
    """Real case: 196 of 697 releases on one site came with the same rights notice as their text."""
    for bio in (D_HOUSE, R_HOUSE):
        rows = [rel(bio, f"2025-06-0{i}", f"{BOX}\n\nWe need {PHRASE} now.", n=i, title=title)
                for i, title in enumerate(("On housing", "On China", "On the budget"), 1)]
        index, records = world([*rows, rel(bio, "2025-06-09", title="On farms")])
        counts = dict(records[bio]["topics"])
        assert (_held(records, bio)["total"], _held(records, bio)["headline_only"]) == (4, 3)
        assert counts["immigration"] == 0 and counts["housing"] == counts["china"] == 1
        assert records[bio]["repeated"] == []
        page = text_of(html_of(index, records[bio]))
        assert "We read the headline and text of 1 of them." in page
        assert "Counted by headline only 3. What our source gave as the text is empty" in page


def test_one_release_posted_twice_is_counted_once_with_its_text():
    """Real case: 2026-09-01, one tribute posted as "Congressman Harris Honors ..." and "Rep. Mark Harris Honors ..."."""
    first, again = ("Congressman Harris Honors Retiring ATF Agent Darren Solomon",
                    "Rep. Mark Harris Honors Retiring ATF Agent Darren Solomon")
    text = f"The member honors retiring ATF agent Solomon and speaks about housing. {OWN}"
    for bio in (D_HOUSE, R_HOUSE):
        index, records = world([rel(bio, "2026-09-01", text, n=1, title=first), rel(bio, "2026-09-01", text, n=2, title=again)],
                               as_of="2026-12-01")
        held = _held(records, bio)
        assert (held["total"], held["reposted"], held["headline_only"]) == (1, 1, 0)
        assert dict(records[bio]["topics"])["housing"] == 1
        assert "Posted twice 1. Counted once above." in text_of(html_of(index, records[bio]))

    def held(titles, days=("2025-06-02", "2025-06-02"), body=text):
        h = _held(world([rel(D_HOUSE, d, body, n=i, title=t) for i, (t, d) in enumerate(zip(titles, days))])[1])
        return h["total"], h["reposted"], h["headline_only"]
    assert held((first, first)) == (1, 1, 0)
    # Separate releases stay separate: far apart, another subject, or a headline that differs in a date or a number.
    assert held((first, again), ("2025-06-02", "2025-06-20")) == (2, 0, 2)
    assert held(("Harris Statement on Farms", "Harris Statement on Housing")) == (2, 0, 2)
    assert held(("Accepting Nominations for August Veteran Servant Leader Awards",
                 "Accepting Nominations for Spring Veteran Servant Leader Awards")) == (2, 0, 2)
    assert held(("Harris Votes Against the Long Budget Bill H.R. 101", "Harris Votes Against the Long Budget Bill H.R. 102")) == (2, 0, 2)
    # A sidebar that has nothing to do with either headline is not their text.
    assert held((first, again), body=BOX) == (2, 0, 2)


def _listed(tail, title="Harris Opens New Office", head=()):
    """One release whose stored text carries `tail`, beside two others whose headlines the tail can hold."""
    others = [rel(D_HOUSE, "2025-06-03", f"An affordable housing bill. {OWN} One.", n=1, title=ITEM_A),
              rel(D_HOUSE, "2025-06-04", f"{ITEM_B_TEXT} {OWN} Two.", n=2, title=ITEM_B)]
    mine = rel(D_HOUSE, "2025-06-05", "\n\n".join([*head, *tail]), n=3, title=title)
    return mp.ReleaseTexts({D_HOUSE: [*others, mine]}, {}, {}).own(mine)


ITEM_A, ITEM_B = "Harris Introduces Affordable Housing Bill in the House", "Harris Leads Letter on China and Farm Imports"
ITEM_B_TEXT = "Today the member led a letter on China with nine other members."
BODY = f"The new office opens on Monday. {OWN}"


def test_other_releases_listed_on_the_page_are_taken_out():
    """Real cases: a carousel in place of the text, a "MORE:" list, "Related News" with dates, headlines with teasers."""
    assert _listed(["Related News", ITEM_A, "June 3, 2025 | Posted in Press Releases"], head=[BODY]) == BODY
    assert _listed(["MORE:", ITEM_A.upper(), "An older headline we don\u2019t hold, from \u201cbefore\u201d", "###"], head=[BODY]) == BODY
    assert _listed([ITEM_A, "WASHINGTON, D.C. \u2014 Today, the member...", ITEM_B, ITEM_B_TEXT], head=[BODY]) == BODY
    # Nothing but a list: no text at all, so the headline is all we read.
    assert _listed([ITEM_A, "WASHINGTON \u2014 Today, the...", "An Older Headline We Never Held", "WASHINGTON \u2014 Last week..."]) is None
    # Real text after the headline stays. Only the headline and its teaser go.
    after = "Residents asked for longer hours. The office will also open on Saturdays from now on, and staff will help with claims."
    assert _listed([ITEM_B, ITEM_B_TEXT, after], head=[BODY]) == mp._BREAK.join([BODY, after])


def test_a_release_that_names_a_headline_itself_keeps_its_text():
    own = "Harris Opens New Office"
    assert _listed([own, BODY]) == mp._BREAK.join([own, BODY])                       # its own headline
    assert _listed([ITEM_A, BODY]) == mp._BREAK.join([ITEM_A, BODY])                 # a second headline over its text
    linked = ["In June the member said in", ITEM_A, ", which passed the committee last week."]
    assert _listed(linked, head=[BODY]) == mp._BREAK.join([BODY, *linked])           # a link inside a sentence
    inline = f"In June the office posted {ITEM_A}, and more followed."
    assert _listed([inline], head=[BODY]) == mp._BREAK.join([BODY, inline])
    others = {mp._plain("On Housing"): [{"title": "On Housing", "text": ""}]}
    assert not mp.listed_items([BODY, "Our Plan", BODY], [False] * 3, own, others)


def test_every_hyphen_inside_a_word_reads_as_one():
    rows = [rel(D_HOUSE, f"2025-06-0{i}", f"Day {i}: the high{dash}speed rail plan. {OWN}", n=i)
            for i, dash in enumerate("-\u2010\u2011\u2012\u2013", 1)]
    _index, records = world(rows, {"high-speed rail plan": entry()})
    assert [(r["p"], r["releases"]) for r in records[D_HOUSE]["repeated"]] == [("high-speed rail plan", 5)]


def test_a_box_inside_real_releases_is_taken_out_and_the_rest_is_read():
    def rows(count, own=OWN):
        return [rel(D_HOUSE, f"2025-06-{i + 1:02d}", f"Item {i}. {own}\n\n{BOX}", n=i, title=f"Headline {i}")
                for i in range(count)]
    for count, immigration in ((mp.SHARED_HEADLINES - 1, mp.SHARED_HEADLINES - 1), (mp.SHARED_HEADLINES, 0)):
        _index, records = world(rows(count))
        assert dict(records[D_HOUSE]["topics"])["immigration"] == immigration
        assert _held(records)["headline_only"] == 0
    # A box plus a stray line is still not the release's own text. A short release with no box is.
    assert _held(world(rows(6, "Short line."))[1])["headline_only"] == 6
    assert _held(world([rel(D_HOUSE, "2025-06-02", "The senator endorses the tariffs."), rel(D_HOUSE, "2025-06-03", "")])[1])["headline_only"] == 1
    # Judged inside one site: the same words on five members' sites are not one site's box.
    spread = [rel(b, "2025-06-02", f"{b} {OWN}\n\n{BOX}", title=b) for b in (D_HOUSE, R_HOUSE, R_SENATE, "S000033", "W000817")]
    assert all(dict(world(spread)[1][b]["topics"])["immigration"] == 1 for b in (D_HOUSE, "S000033"))


def _oath(bio, text=None, n="oath"):
    name = OFFICES[bio]["name"]
    return rel(bio, "2025-01-03", text or f"U.S. Representative {name} to be sworn in as a member of the United States House "
               f"of Representatives by the Speaker of the House. The Honorable {name} was elected in {bio[1:]}.",
               n=n, title="Taking the Oath of Office")


NEW = ("B001321", "B001322", "B001327", "F000482", "J000310", "M001232")       # MI, WA, PA, ND, TX, MD


def test_website_template_posts_are_left_out_and_said_so():
    own = _oath("B001323", f"On the day of the oath of office I introduced three Alaska bills. {OWN * 5}")
    index, records = world([*map(_oath, NEW), own, rel(NEW[0], "2025-02-03")])
    assert [_held(records, b)["template"] for b in NEW] == [1] * len(NEW)
    assert _held(records, NEW[0])["total"] == 1 and records[NEW[0]]["months"][0][1] == 0
    assert "Website template posts 1. Not counted here." in text_of(html_of(index, records[NEW[0]]))
    assert _held(records, "B001323") == {**_held(records, "B001323"), "total": 1, "template": 0}
    # The same headline over a text about something else is the site's sidebar, not a release.
    sidebar = _oath("W000830", f"Hockey challenge raises money for charity. {OWN * 5}")
    assert _held(world([*map(_oath, NEW), sidebar])[1], "W000830")["template"] == 1


def test_a_joint_statement_and_a_small_group_are_not_template_posts():
    names = ", ".join(OFFICES[b]["name"] for b in NEW)
    joint = [rel(b, "2025-07-24", f"{names} released a joint statement on the farm bill today.", title="Joint statement") for b in NEW]
    assert not any(_held(world(joint)[1], b)["template"] for b in NEW)
    assert not any(_held(world([_oath(b) for b in NEW[:3]])[1], b)["template"] for b in NEW[:3])


def test_a_release_dated_outside_the_seat_is_not_this_members():
    """Real case: two releases of 2025-01 on a site whose member took the seat on 2025-04-02."""
    start = MEMBERS["F000484"][0]["start"]
    assert start == "2025-04-02"
    host = site_on("F000484", start)
    index, records = world([rel("F000484", "2025-01-15", host=host), rel("F000484", "2025-05-02", host=host)])
    held = _held(records, "F000484")
    assert (held["total"], held["outside_seat"], held["first"]) == (1, 1, "2025-05-02")
    assert not any(total for _m, total, _j, seat in records["F000484"]["months"] if seat == "out")
    assert "Dated outside the seat dates 1. Not counted here." in text_of(html_of(index, records["F000484"]))


def test_a_phrase_never_runs_across_a_paragraph_break():
    """Real case: "terrorist attacks:" and "Twenty-five years ago" on the next line read as one phrase."""
    phrase = "terrorist attacks twenty-five years"
    index = mp.phrase_index([phrase])
    assert mp.phrases_in("The terrorist attacks twenty-five years on.", index) == {phrase}
    rows = [rel(D_HOUSE, d, f"On the terrorist attacks:\n\nTwenty-five years ago, {i}. {OWN}", n=i)
            for i, d in enumerate(("2025-06-02", "2025-06-03", "2025-06-04"))]
    assert world(rows, {phrase: entry()})[1][D_HOUSE]["repeated"] == []


# --- which repeats are listed ----------------------------------------------------------------------
def _said(bio, sentences, start=1):
    return [rel(bio, f"2025-07-{i:02d}", f"{line} {i}. {OWN}", n=i, title=f"Said {i}") for i, line in enumerate(sentences, start)]


def test_a_phrase_that_always_runs_on_into_another_word_is_not_listed():
    cut, whole = "expand access to clean", "expand access to clean water"
    rows = _said(D_HOUSE, [f"We {whole} for all"] * 4)
    index, records = world(rows, {cut: entry(), whole: entry()})
    assert [r["p"] for r in records[D_HOUSE]["repeated"]] == [whole]
    assert index["phrase_pool"]["repeated_but_not_whole"] == 1
    # Read over every office's releases, so one office's habit does not decide it.
    assert mp.WHOLE_END == 0.8 and not mp.is_whole_wording("of nvidia chips") and mp.is_whole_wording("the cuban people")


def test_pieces_of_one_wording_are_merged():
    rows = _said(R_HOUSE, [f"This is for {LONGER}, today"] * 3)
    phrases = {PHRASE: entry(), LONGER: entry()}
    assert [r["p"] for r in world(rows, phrases)[1][R_HOUSE]["repeated"]] == [LONGER]
    rows += _said(R_HOUSE, [f"This is for {PHRASE}, today"] * 4, start=10)
    assert [r["p"] for r in world(rows, phrases)[1][R_HOUSE]["repeated"]] == sorted([PHRASE, LONGER])
    same = {"1": "", "2": "", "3": ""}
    assert mp.fold_overlaps({"rising costs of farm fuel": same, "farm fuel and feed": same}) == ["rising costs of farm fuel"]
    assert len(mp.fold_overlaps({"rising costs of farm": same, "farm fuel and feed": same})) == 2


def test_the_list_opens_on_the_same_number_for_everyone_and_folds_the_rest():
    phrases = {f"lower {word} prices": entry() for word in
               "apple beef butter corn dairy drug egg energy fish fuel grain housing milk oat rent".split()}
    for bio in (D_HOUSE, R_HOUSE):
        index, records = world(_said(bio, [", ".join(phrases) + ", by"] * 3), phrases)
        page = html_of(index, records[bio])
        section = page[page.index("releases repeat</h2>"):page.index("<h2>Topics")]
        assert section.split("<details")[0].count("<li>") == ms.SHOWN_FIRST == 12
        assert "Show 3 more phrases" in section and section.count("<li>") == 15 and 'id="ptools" hidden' in section
    index, records = world(_busy(D_HOUSE))
    assert 'id="ptools"' not in html_of(index, records[D_HOUSE])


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
    masked = [rel(D_HOUSE, d, f"{PHRASE}, said <private-individual-0123abcd> {i}.", n=i) for i, d in enumerate(days)]
    index, records = world(masked)
    assert [link[1] for link in records[D_HOUSE]["repeated"][0]["links"]] == ["", "", ""]
    page = html_of(index, records[D_HOUSE])
    assert page.count("link withheld for privacy") == 3 and "private-individual" not in page
    assert "private-individual" not in json.dumps(records)
    # A day that can be linked is used before one that cannot.
    _index, records = world([*masked, rel(D_HOUSE, "2025-06-11", f"Again {PHRASE}.")])
    assert sum(bool(link[1]) for link in records[D_HOUSE]["repeated"][0]["links"]) == 1
    rows = _busy(D_HOUSE)
    rows[0]["url"] = f"{site_on(D_HOUSE, '2025-06-02')}/withheld-0123456789abcdef"
    assert world(rows)[1][D_HOUSE]["repeated"][0]["links"][0] == ["2025-06-02", ""]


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
        records[D_HOUSE].update(repeated=[row])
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
    assert page.count("<script") == 1 and "alert(1)<" not in page and "javascript:" not in page and '"onclick="' not in page
    index["members"][0].update(name=bad, state=bad)
    assert "alert(1)<" not in ms.index_body(index) and ms.index_body(index).count("<script") == 1


# --- words, list and cadence -----------------------------------------------------------------------
def test_the_page_words_hold_no_verdict_and_no_long_dash():
    index, records = world(_busy(D_HOUSE) + _busy("S000033"), {PHRASE: entry()})
    pages = [ms.index_body(index), *(html_of(index, records[b]) for b in (D_HOUSE, "S000033", "G000596", "T000493", "K000401"))]
    for page in pages:
        words = text_of(page)
        assert not re.search(r"(?i)\b(scor\w*|rank\w*|most|flip\w*|percent\w*|top|on-script|leader\w*)\b",
                             words.replace("The top of each chart", "")), words
        assert ("Topics" not in words or words.count("A release can quote other people") == 1)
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
        assert run(rows, "2026-12-10") == {"due": "full", "members": len(MEMBERS) - 1, "written": len(MEMBERS) - 1}
        assert run([*rows, rel(R_HOUSE, "2026-12-13")], "2026-12-14") == {"due": ""}
        # A seat changes hands on 2026-12-15 in the committed roster, before the 56 days are up. Only the
        # members concerned are written: the other office's new release waits for the next full pass.
        result = run([*rows, rel(R_HOUSE, "2026-12-15")], "2026-12-15")
        changed = {b for b in MEMBERS if util.read_json(out / "members" / f"{b}.json")["as_of"] == "2026-12-15"}
        ended = {b for b, held in MEMBERS.items() if held[-1]["end"] == "2026-12-15"}
        assert changed == {"B000944"} | ended and result == {"due": "seats", "members": len(MEMBERS), "written": len(changed)}
        assert util.read_json(out / "members" / f"{D_HOUSE}.json")["as_of"] == "2026-12-10"
        index = util.read_json(out / "members" / "index.json")
        assert (index["as_of"], index["seats_as_of"], len(index["members"])) == ("2026-12-10", "2026-12-15", len(MEMBERS))
        assert "dated through 2026-12-10" in ms.index_body(index) and "left 2026-12-15" in ms.index_body(index)
        assert run(rows, "2026-12-16") == {"due": ""}
        assert mp.due("2027-02-03", out, ROSTER) != "full" and mp.due("2027-02-04", out, ROSTER) == "full"
        assert run([*rows, rel(R_HOUSE, "2026-12-15")], "2027-02-04")["due"] == "full"
        assert util.read_json(out / "members" / f"{R_HOUSE}.json")["held"]["total"] == 1
        # An empty roster file never empties the pages.
        assert mp.refresh(rows, ledger, as_of="2027-04-10", out_dir=out, roster_table={"offices": {}})["members"] == 0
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
