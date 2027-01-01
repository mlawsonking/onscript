"""A phrase in our releases from before 2025 is never presented as new, and no office is named as first for
it (docs/43 rows 1, 2, 5, 8, 11, 12). $0, no network."""
import io
import json
import re
import sys
import tempfile
from contextlib import redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from pipeline import attribution, boilerplate, build, config, denominators, distill, earlier_use, fetch, normalize, office_gaps, post_bluesky, public_strings, site, status_exports, util, verify  # noqa: E402
from scripts import build_earlier_use  # noqa: E402
from _checked_none import checked_none  # noqa: E402

HELD, NONE, NEW = "protect voting rights now", "lower energy costs now", "fund rural hospitals now"
TABLE = {"phrases": {build.phrase_slug(HELD): [1212, "2009-03-04"], build.phrase_slug(NONE): [0]}}


class _table(checked_none):
    def __init__(self):
        self.table = TABLE


def _page(ngram):
    return site.phrase_page_body({
        "ngram": ngram, "slug": build.phrase_slug(ngram), "peak_units": 20,
        "first_seen": {"date": "2025-03-04", "bioguide": "B000001", "tie": [], "precision": "day", "lane": 1,
                       "corpus_start": "2025-01-01"},
        "series": [{"day": "2025-03-04", "D": 1, "R": 20}]}, evidence={"phrases": {}})


def test_the_three_answers_and_what_each_page_says():
    with _table():
        held, none, new = _page(HELD), _page(NONE), _page(NEW)
    assert "Also used before 2025: at least 1,212 releases we hold. The earliest we found is dated 2009-03-04." in held
    assert public_strings.EARLIER_USE_NONE in none
    assert public_strings.EARLIER_USE_UNCHECKED in new
    for page in (held, new):
        assert "first observed office" not in page and "First observed" not in page
        assert f"<dt>{public_strings.FIRST_DAY_LABEL}</dt><dd>2025-03-04</dd>" in page
    assert "first observed office" in none
    for page in (held, none, new):
        assert "first ever" not in page.lower() and "later phase" not in page
    one = earlier_use.held_sentence({"state": "held", "releases": 1, "earliest": "2023-03-16"})
    assert one == "Also used before 2025: at least 1 release we hold. The earliest we found is dated 2023-03-16."


def test_the_dark_origination_row_obeys_the_same_rule():
    row = {"peak_units": 53, "congress": 119, "first_seen": {"date": "2025-03-04", "bioguide": "B000001", "tie": []}}
    with _table():
        assert " by " not in site._origination_line({**row, "ngram": HELD})
        assert " by " not in site._origination_line({**row, "ngram": NEW})
        assert " by " in site._origination_line({**row, "ngram": NONE})


def test_a_line_that_names_a_first_office_nobody_supplied_is_refused():
    line = "The most synchronized phrase is x y z, first recorded in our corpus from Tom Cole (R-OK)."
    stats = {"schema_version": 0, "day": "2026-12-30", "statements": 40, "top_phrase": {"text": "x y z", "members": 5}}
    ok, reasons = verify.verify_daily_line({"composite": line}, "{}", stats=stats)
    assert not ok and verify.daily_line_reason_categories(reasons) == ["first-use"]
    assert set(verify.daily_line_reason_categories(reasons)) <= set(site.REJECTION_CATEGORY_TEXT)
    top = {"text": "x y z", "members": 5, "first_sayer": "Tom Cole", "first_sayer_party": "R", "first_sayer_state": "OK"}
    supplied = {**stats, "top_phrase": top}
    assert verify.verify_daily_line({"composite": line}, "{}", stats=supplied)[0]
    other = {**stats, "top_phrase": {**top, "first_sayer": "Ted Lieu", "first_sayer_party": "D", "first_sayer_state": "CA"}}
    assert not verify.verify_daily_line({"composite": line}, "{}", stats=other)[0]
    # A member's own quoted words, and the plain template, are not claims of origin.
    assert not earlier_use.claims_origin('5 of us carried "first used in 1994".')
    assert not earlier_use.claims_origin("We thank first responders on the first day.")
    assert not earlier_use.claims_origin(distill._compose_dry(stats))


def test_the_assembly_stage_offers_a_first_office_only_when_checked():
    """The one place that hands the voice a name asks earlier_use, and withholds a shared first day."""
    source = (ROOT / "pipeline" / "run_assemble.py").read_text(encoding="utf-8")
    gate = source[source.index("fsm = rmap.get(fsb)"):source.index('"first_sayer": _name(')]
    assert "earlier_use.may_name_first_office(r[\"ngram\"])" in gate and '.get("tie")' in gate
    with _table():
        assert [earlier_use.may_name_first_office(p) for p in (HELD, NONE, NEW, "", None)] == [
            False, True, False, False, False]


def _receipts(ngram):
    day = {"daily_lines": {"D": {"composite": "We spoke."}},
           "top_synchronized": [{"party": "D", "ngram": ngram, "day_peak": 7, "first_seen": {"date": "2025-03-04"}}]}
    return [p for p in post_bluesky.build_thread("2026-12-30", "D", day) if "Receipts:" in p][0]


def test_the_receipts_post_says_what_the_check_found():
    with _table():
        assert "(also used before 2025: at least 1,212 releases we hold, the earliest we found dated 2009-03-04)." in _receipts(HELD)
        assert "(first recorded in our corpus 2025-03-04)." in _receipts(NONE)
        assert "(first recorded since January 2025 on 2025-03-04)." in _receipts(NEW)
        assert all(len(_receipts(p)) <= 300 for p in (HELD, NONE, NEW))
        assert len(_receipts("unconstitutional administration immigration enforcement infrastructure appropriations")) <= 300


def test_stored_lines_and_threads_keep_their_words_and_carry_a_note():
    named = "The phrase was first recorded in our corpus from Tom Cole (R-OK)."
    with _table():
        note = site.first_use_note(named, {"top_phrase": {"text": HELD}})
        assert "1,212 releases" in note and "keeps the original wording" in note
        assert public_strings.EARLIER_USE_UNCHECKED in site.first_use_note(named, {"top_phrase": {"text": NEW}})
        assert site.first_use_note(named, {"top_phrase": {"text": NONE}}) == ""
        assert site.first_use_note("We released 4 statements today.", {"top_phrase": {"text": HELD}}) == ""
    thread = {"party": "D", "day": "2026-12-01", "root_uri": "at://x", "thread": [named]}
    assert site.esc(public_strings.POSTED_FIRST_USE_NOTE) in site.posts_log_body([thread])
    thread["thread"] = ["x (first recorded since January 2025 on 2025-03-04)."]
    assert site.esc(public_strings.POSTED_FIRST_USE_NOTE) not in site.posts_log_body([thread])


def test_every_published_line_that_named_an_office_carries_the_note_or_was_checked():
    """Real records (docs/37 rule 2): no day page prints a first office for a phrase with earlier use, bare."""
    seen = {"D": 0, "R": 0}
    for path in sorted((config.DERIVED / "days").glob("*.json")):
        for party, line in (json.loads(path.read_text(encoding="utf-8")).get("daily_lines") or {}).items():
            text, stats = (line or {}).get("composite") or "", (line or {}).get("stats") or {}
            if not earlier_use.claims_origin(text):
                continue
            state = earlier_use.lookup((stats.get("top_phrase") or {}).get("text"))["state"]
            if state != earlier_use.NONE:
                assert site.first_use_note(text, stats), (path.stem, party)
                seen[party] += 1
    assert seen["D"] >= 50 and seen["R"] >= 35


def test_the_committed_table_is_well_formed():
    data = json.loads(earlier_use.PATH.read_text(encoding="utf-8"))
    assert data["method_version"] == earlier_use.METHOD_VERSION and data["before"] == earlier_use.BEFORE
    assert data["source"]["releases"] > 500_000 and data["source"]["last_date"] < earlier_use.BEFORE
    assert len(data["phrases"]) > 3000
    for slug, row in data["phrases"].items():
        assert re.fullmatch(r"[0-9a-f]{16}", slug)
        assert row == [0] or (row[0] > 0 and "2001-01-01" <= row[1] < earlier_use.BEFORE), slug


def test_every_other_wording_of_origin_is_refused():
    top = {"text": "x y z", "members": 5, "first_sayer": "Tom Cole", "first_sayer_party": "R", "first_sayer_state": "OK"}
    right = "first recorded in our corpus from Tom Cole (R-OK)"
    for bad in ("first introduced by Tom Cole (R-OK)", "originating with Tom Cole", "which began with Tom Cole",
                "first voiced by Ted Lieu", "first noted from the Senate", "coined in Oklahoma", "a phrase started by one office",
                "introduced by Ted Lieu", "traced to Ohio", "first recorded from Tom Cole (R-OK)", "used by Ted Lieu (D-CA)",
                right + ", after Tom Cole said it", right + ", and first voiced by Ted Lieu",
                "first recorded in our corpus from Ted Lieu (D-CA), not Tom Cole", "a phrase Ted Lieu (D-CA) brought"):
        line = f"The most synchronized phrase is x y z, {bad}."
        assert earlier_use.claims_origin(line, top), bad
        ok, reasons = verify.verify_daily_line({"composite": line}, "{}", stats={
            "schema_version": 0, "day": "2026-12-30", "statements": 40, "top_phrase": top})
        assert not ok and "first-use" in verify.daily_line_reason_categories(reasons), bad
    assert not earlier_use.claims_origin(f"The most synchronized phrase is x y z, {right}.", top)
    # No wording of origin has to be foreseen: the line may not name an office at all, supplied or not.
    bare = {"text": "x y z", "members": 5}
    for tail in (", which we owe to Tom Cole", ", from Tom Cole of Oklahoma", ", a gift of tom cole", ", heard in Ohio before anywhere",
                 ", the work of Rep. Smith", ", thanks to one of our own", ", by way of the gentleman from the plains",
                 ". Cole gave it to us", ", as Zebulon Quux has it"):
        line = f"The most synchronized phrase is x y z{tail}."
        for given in (bare, top):
            stats = {"schema_version": 0, "day": "2026-12-30", "statements": 40, "top_phrase": given}
            ok, reasons = verify.verify_daily_line({"composite": line}, "{}", stats=stats)
            assert not ok and "first-use" in verify.daily_line_reason_categories(reasons), tail
    for fine in ("We released 40 statements today. Our most synchronized phrase, used by 5 of us: x y z.",
                 'Today 5 of us carried "Senator Tom Cole of Ohio said so." Beyond that, Congress and the Senate are quiet.',
                 f"The most synchronized phrase is x y z, {right}."):
        assert not earlier_use.names_an_office(fine, top), fine
    for tail in (". AOC had it in hand before we did", ". Bernie said it before the rest of us", ", from President Trump",
                 ", which President Trump gave us", ". Owed to Zebulon Quux", ", owed to a senator", ". The words are owed to Ohio", ". We stand with Leader Jeffries", ". Today Cole joins us"):
        assert earlier_use.names_an_office(f"The most synchronized phrase is x y z{tail}.", bare), tail
    # A name that is no member's, with no wording of origin beside the phrase, is ordinary news.
    for fine in ("5 of us call on President Trump to act. Our most synchronized phrase is x y z.",
                 "x y z. Our statements touch the conduct owed to them.",      # 2026-10-19 D
                 "We demand the Epstein files, with 6 of us raising x y z.", "We press President Trump on x y z, raised by 6 of us.",
                 "Ahead of Veterans Day, 9 of us honor those who served. The phrase is x y z.",
                 "We mark the Green New Deal on Capitol Hill, 4 of us, with x y z."):
        assert not earlier_use.names_an_office(fine, bare) and not earlier_use.claims_origin(fine, bare), fine
    # The code's own template, and a phrase that itself contains such a word, are not claims.
    assert not earlier_use.claims_origin("Our most synchronized phrase, used by 5 of us: the next generation.")
    assert not earlier_use.claims_origin("Most synchronized: the first ever tax cut, 5 of us.", {"text": "the first ever tax cut"})


def test_no_published_line_without_a_first_office_is_flagged():
    """The rule is wide, so it is measured on every stored line: it fires only where an office was named."""
    for path in sorted((config.DERIVED / "days").glob("*.json")):
        for party, line in (json.loads(path.read_text(encoding="utf-8")).get("daily_lines") or {}).items():
            text, stats = (line or {}).get("composite") or "", (line or {}).get("stats") or {}
            phrase = {"text": (stats.get("top_phrase") or {}).get("text")}
            assert earlier_use.claims_origin(text, phrase) == ("first recorded" in text), (path.stem, party)
            rest = re.sub(r"(?:, )?first recorded (?:in our corpus )?from .{2,60}?\([DRI]-[A-Z]{2}\)", "", text)
            assert not earlier_use.names_an_office(rest, phrase), (path.stem, party)


def test_a_damaged_table_means_unchecked_and_says_so():
    good = json.dumps({"method_version": earlier_use.METHOD_VERSION, "before": earlier_use.BEFORE, "phrases": {}})
    damaged = [b"", b"{", good[:-9].encode(), b"\xff\xfe\x00bad", b"[]", b"null", b'{"phrases": []}', b'{"phrases": null}',
               b'{"phrases": {}}', b"[" * 100000]
    for body in damaged + [None]:
        with tempfile.TemporaryDirectory() as folder, redirect_stderr(io.StringIO()) as err:
            path = Path(folder) / "earlier-use.json"
            if body is not None:
                path.write_bytes(body)
            data = earlier_use.table(path)
            assert earlier_use.lookup(HELD, data)["state"] == "unchecked" and not earlier_use.may_name_first_office(HELD, data)
            assert "::error::[earlier-use]" in err.getvalue(), body
    slug = build.phrase_slug(HELD)
    for row in ([False], [-1], [True, "2009-03-04"], [0, "2009-03-04"], [0.0], [], [3], [3, None], [3, "2025-02-01"], [3, "soon"],
                ["0"], 0, None, {}, "0", [3, "2009-03-04", 1]):
        assert earlier_use.lookup(HELD, {"phrases": {slug: row}}) == {
            "state": "unchecked", "releases": None, "earliest": None}, row
    assert earlier_use.lookup(HELD, {"phrases": {slug: [0]}})["state"] == "none"


def test_no_phrase_page_retired_or_not_names_an_office_for_an_older_phrase():
    """Real records. 86 of the pages that named one were retired pages, which the first count skipped."""
    retired = 0
    for slug, record in site.phrase_records():
        if earlier_use.may_name_first_office(record["ngram"]):
            continue
        page = site.phrase_page_body(record)
        assert "first observed office" not in page and "tied observations" not in page, slug
        retired += bool(record.get("no_longer_tracked"))
    assert retired > 50


def test_public_files_give_no_office_unless_checked_and_none_was_found():
    first = {"date": "2025-03-04", "bioguide": "B000001", "statement": "sha256:x", "tie": ["C000001"], "precision": "day"}
    alone = {**first, "tie": []}
    rows = [{"ngram": HELD, "party": "D", "first_seen": first}, {"ngram": NEW, "party": "R", "first_seen": first},
            {"ngram": NONE, "party": "D", "first_seen": alone}, {"ngram": NONE, "party": "R", "first_seen": first}]
    with _table():
        files = {**status_exports.static_exports({}, [], {"by_peak": rows, "by_velocity": rows}),
                 **status_exports.experimental_exports({}, [], {"by_peak": rows}, [])}
    phrases = json.loads(files["api/v1/phrases.json"])["payload"]
    lists = [phrases["by_peak"], phrases["by_velocity"], json.loads(files["api/v1/bulk.json"])["payload"]["phrases"]["by_peak"],
             json.loads(files["api/v1/resources/phrases.json"])["payload"]["phrases"]]
    for held, new, none, tied in lists:
        for row in (held, new):
            assert set(row["first_seen"]) == set(first) and row["first_seen"]["date"] == "2025-03-04"
            assert row["first_seen"]["bioguide"] is None and row["first_seen"]["statement"] is None and row["first_seen"]["tie"] == []
        assert none["first_seen"] == alone
        assert tied["first_seen"]["bioguide"] is None and tied["first_seen"]["tie"] == ["C000001"]
        assert [r["earlier_use_status"] for r in (held, new, none)] == [
            "used before 2025", "not checked", "no use before 2025 found"]
    assert not any(b"B000001" in body for name, body in files.items() if name.endswith(".csv"))
    assert rows[0]["first_seen"]["bioguide"] == "B000001"            # the stored record is not changed


def test_the_builder_reads_the_whole_release_and_counts_each_once():
    member = {"party": "Republican"}
    base = {"date": "2012-06-05", "member": member}
    gas = "lower the gas tax"
    cases = [                                                                    # (record, is the phrase in it)
        ({**base, "url": "https://a.house.gov/1", "text": "We will lower the gas tax now."}, True),
        ({**base, "url": "https://a.house.gov/1b", "text": "We will lower  the gas tax now."}, True),   # the same release
        ({**base, "url": "https://b.house.gov/2", "text": "### We must lower the gas\ntax."}, True),     # text after the mark
        ({**base, "url": "https://c.house.gov/3", "text": "We lower the gas. Tax cuts follow."}, False),
        ({**base, "url": "https://d.house.gov/4", "text": "Originally published in X. Lower the gas tax."}, True),
        ({**base, "url": "https://e.house.gov/5", "text": "Lower the gas-tax.", "member": {}}, True),
        ({**base, "url": "https://f.house.gov/6", "text": "Contact: A. B. We lower the gas tax."}, True),  # one line
        ({**base, "url": "https://g.house.gov/7", "text": "Lower the gas tax.", "date": "2025-01-01"}, None),
    ]
    with tempfile.TemporaryDirectory() as folder:
        month = Path(folder) / "2012-06.jsonl"
        month.write_text("\n".join(json.dumps(r) for r, _ in cases), encoding="utf-8")
        build_earlier_use._init([gas])
        found = build_earlier_use.scan_month(str(month))
    assert [bool(r[3]) for r in found] == [hit for _, hit in cases if hit is not None]
    assert found[0][0] == found[1][0] and len({r[0] for r in found}) == len(found) - 1
    # "[t]o provide" was the source of two published fragments; hyphens and apostrophes fold.
    text = "### OIG\u2019s mission is [t]o provide independent oversight in real-time."
    wanted = {build_earlier_use.fold(g) for g in ("mission is t o provide independent", "oversight in real time", "oig's mission is")}
    assert build_earlier_use.phrases_in(text, frozenset(wanted), (3, 4, 6)) == wanted


def test_the_reviewed_faults_are_fixed_in_the_committed_table():
    assert earlier_use.lookup("protect public safety")["earliest"] <= "2013-01-30"
    assert earlier_use.lookup("in real time")["releases"] >= 800
    for fragment in ("o provide independent oversight and promote", "mission is t o provide independent"):
        assert earlier_use.lookup(fragment)["state"] == "held"


# --- what the counts leave out --------------------------------------------------------------------------
def _seat(party, start, end, chamber="House"):
    return {"party": party, "chamber": chamber, "start": start, "end_exclusive": end, "state": "XX"}


ROSTER = {"provenance": {"retrieved_at": "2026-12-25T00:00:00Z"}, "offices": {
    "A1": {"name": "Has Releases", "intervals": [_seat("Democrat", "2025-01-03", "2027-01-03")]},
    "A2": {"name": "Left Early", "intervals": [_seat("Democrat", "2025-01-03", "2025-05-21")]},
    "B1": {"name": "No Releases", "intervals": [_seat("Republican", "2025-01-03", "2027-01-03")]},
    "B2": {"name": "Long Gone", "intervals": [_seat("Republican", "2021-01-03", "2025-01-03")]},
    "B3": {"name": "Also Has", "intervals": [_seat("Republican", "2025-01-03", "2027-01-03")]}}}


def _stmt(bio, url, day, lane=1):
    return {"lane": lane, "url": url, "published_at": day, "member": {"bioguide": bio}}


def test_office_gaps_use_one_rule_for_every_party_and_stop_at_the_roster_horizon():
    record = office_gaps.build([
        _stmt("A1", "https://a.house.gov/1", "2025-02-01"), _stmt("B3", "https://b.house.gov/1", "2027-01-20"),
        _stmt(None, "https://www.speaker.gov/x", "2026-10-13"), _stmt(None, "https://majorityleader.gov/x", "2026-09-30"),
        _stmt(None, "https://a.house.gov/2", "2026-09-01"), _stmt("B1", "https://bsky.app/x", "2026-01-01", lane=2),
    ], roster_table=ROSTER)
    assert record["through"] == "2027-01-02"
    got = {p: (r["offices"], [m["name"] for m in r["none_held"]]) for p, r in record["parties"].items()}
    assert got == {"D": (2, ["Left Early"]), "R": (2, ["No Releases"]), "I": (0, [])}
    html = site.office_gaps_html(record)
    assert "1 of 2 Democratic offices, 1 of 2 Republican offices and 0 of 0 Independent offices" in html
    assert "That is 2 with text, the earliest dated 2026-09-30." in html
    assert "We cannot tell whether an office published nothing" in html and "silent" not in html
    general = site.office_gaps_html(None)
    assert public_strings.OFFICE_GAPS_GENERAL in general and "None" not in general and "0 of" not in general


def test_only_a_sourced_address_credits_a_member_the_term_data_gives_no_site():
    """tedford.house.gov, 2026-11-30: three releases went to nobody because the roster had no address."""
    got = attribution.correct(None, "https://tedford.house.gov/media/1", "2026-12-01")
    assert got["bioguide"] == "T000493" and got["party"] == "R"
    for url, day in (("https://tedford.house.gov/media/1", "2026-11-29"), ("https://tedford.house.gov/media/1", "2027-01-03"),
                     ("https://tedford.senate.gov/1", "2026-12-01"), ("https://marktedford.com/1", "2026-12-01")):
        assert attribution.correct(None, url, day) is None, (url, day)
    for row in attribution.ADDED_SITES.values():
        assert row["official_url"].endswith((".house.gov", ".senate.gov")) and row["checked"]
        assert row["source"].startswith(("https://www.house.gov/", "https://www.senate.gov/"))


def test_a_surname_in_an_address_credits_nobody():
    def owner(offices, host):
        table = {"offices": {f"X{n}": {"name": name, "intervals": [
            {**_seat("Democrat", start, end), "official_url": url}]} for n, (name, start, end, url) in enumerate(offices)}}
        return attribution.correct(None, f"https://{host}/x", "2026-12-01", index=attribution.build_index(table))
    now = ("2026-11-30", "2027-01-03", None)
    assert owner([("New Reyes", *now)], "reyes.house.gov") is None                    # a predecessor's site
    assert owner([("Old Reyes", "2021-01-03", "2025-01-03", "https://reyes.house.gov"), ("New Reyes", *now)], "reyes.house.gov") is None
    assert owner([("Pat McMorris", *now), ("Cathy McMorris Rodgers", *now)], "mcmorris.house.gov") is None
    assert owner([("Ann Rules", *now)], "rules.house.gov") is None                    # a committee's site
    # Real roster, every address hidden: two members named Grijalva used one site.
    real = json.loads(json.dumps(denominators.load_roster()))
    for row in real["offices"].values():
        for interval in row["intervals"]:
            interval["official_url"] = None
    index = attribution.build_index(real)
    for day in ("2025-02-01", "2025-06-01", "2026-12-01"):
        assert attribution.correct(None, "https://grijalva.house.gov/x", day, index=index) is None


def test_releases_without_text_are_counted_by_party_by_one_rule():
    def rec(url, party, text, day="2026-05-01"):
        return {"url": url, "date": day, "text": text, "member": {"party": party} if party else None}
    records = [rec("https://a.house.gov/1", "Democrat", "words"), rec("https://a.house.gov/2", "Democrat", " \n"),
               rec("https://a.house.gov/3", "Democrat", "words"), rec("https://a.house.gov/4", "Democrat", None),
               rec("https://a.house.gov/4", "Democrat", "it came later"),
               rec("https://b.house.gov/1", "Republican", ""), rec("https://b.house.gov/2", "Republican", "words"),
               rec("https://www.speaker.gov/1", None, "", "2025-01-01"), rec("https://www.speaker.gov/2", None, "words"), {}]
    held = [_stmt("A1", "https://a.house.gov/1", "2026-05-01"), _stmt(None, "https://www.speaker.gov/2", "2026-10-13")]
    record = office_gaps.build(held, records, ROSTER)
    assert record["text_gaps"] == {"D": {"releases": 4, "without_text": 1}, "R": {"releases": 2, "without_text": 1},
                                   "I": {"releases": 0, "without_text": 0}}
    html = site.office_gaps_html(record)
    assert "1 of 4 Democratic releases (25.0%), 1 of 2 Republican releases (50.0%)" in html
    assert "The gap is larger for Republican releases." in html
    assert "1 with text, the earliest dated 2026-10-13, and 1 as an address with no text, the earliest dated 2025-01-01" in html
    big = site.text_gaps_html({"D": {"releases": 57157, "without_text": 258}, "R": {"releases": 38805, "without_text": 288}})
    assert "about 260 of about 57,000 Democratic releases (0.5%), about 290 of about 39,000 Republican releases (0.7%)" in big
    swapped = {"D": record["text_gaps"]["R"], "R": record["text_gaps"]["D"]}
    assert "The gap is larger for Democratic releases." in site.text_gaps_html(swapped)
    assert "same for both" in site.text_gaps_html({"D": swapped["D"], "R": swapped["D"]})
    assert site.esc(public_strings.TEXT_GAPS_GENERAL) in site.office_gaps_html(None)
    # normalize is where they are dropped, and a later pull that has the text brings the release in.
    assert [s["url"] for s in normalize.normalize_records(records[3:5], run_id="t")] == ["https://a.house.gov/4"]


def test_a_second_address_of_a_held_release_is_not_a_gap():
    long = "Doe Announces New Bridge Money"

    def rec(url, title, text, day="2026-05-01", party="Republican"):
        return {"url": url, "date": day, "title": title, "text": text, "member": {"party": party}}
    held = [rec("https://b.house.gov/news/1", "Doe\u2019s Bill Passes", "words"), rec("https://b.house.gov/x?b=2&a=1", "Other", "words"),
            rec("https://b.house.gov/news/3", long, "words"), rec("https://b.house.gov/news/4", "Doe in Town", "words")]
    same = [rec("http://www.b.house.gov/News/1/", "Anything", ""), rec("https://b.house.gov/x?a=1&B=2&utm_source=z", "Other", None),
            rec("https://b.house.gov/media/1", "Doe's bill passes", ""), rec("https://b.house.gov/media/3", long, "", "2026-05-12")]
    gaps = office_gaps.without_text(held + same, attribution.build_index(ROSTER))[0]
    assert gaps["R"] == {"releases": 4, "without_text": 0}
    assert office_gaps.without_text(same + held, attribution.build_index(ROSTER))[0] == gaps       # order does not matter
    real = [rec("https://b.house.gov/media/5", long, "", "2027-05-01"),              # the same headline a year later
            rec("https://b.house.gov/media/6", "Doe in Town", "", "2026-05-03"),     # too short to match across dates
            rec("https://c.house.gov/media/3", long, ""),                            # another site
            rec("https://b.house.gov/media/7", "", ""), rec("https://b.house.gov/media/8", "", ""),   # no headline, no match
            rec("https://b.house.gov/media/9", "A New One", ""), rec("https://b.house.gov/post/9", "A New One", "")]  # one release, twice
    assert office_gaps.without_text(held + same + real, attribution.build_index(ROSTER))[0]["R"] == {"releases": 10, "without_text": 6}


def test_one_text_under_three_headlines_is_disclosed_for_every_party():
    def held(office, n, title, text):
        made = _stmt(office, f"https://{office[0].lower()}.house.gov/{n}", "2026-05-01")
        made["member"]["party"] = "D" if office == "A1" else "R"
        return {**made, "id": f"{office}-{n}", "title": title, "text": text}
    box = "Know your rights.  Sign up here."
    rows = [held("A1", 1, "One", box), held("A1", 2, "Two", box.upper()), held("A1", 3, "Three", box), held("A1", 4, "Four", "its own"),
            held("B1", 1, "One", box), held("B1", 2, "Two", box), held("B1", 3, "TWO!", box)]      # two headlines only
    record = office_gaps.build(rows, (), ROSTER)
    assert record["shared_text"] == {"D": {"releases": 4, "same_text": 3}, "R": {"releases": 3, "same_text": 0},
                                     "I": {"releases": 0, "same_text": 0}}
    assert "3 of 4 Democratic releases, 0 of 3 Republican releases" in site.office_gaps_html(record)
    assert {r["url"] for r in rows if r["id"] in office_gaps.shared_text_ids(rows)} == {f"https://a.house.gov/{n}" for n in (1, 2, 3)}
    general = site.office_gaps_html(None)
    assert site.esc(public_strings.SHARED_TEXT_GENERAL) in general and general.count("their words can count") == 1


def test_a_release_held_twice_is_disclosed_by_one_definition():
    def held(office, n, title, day="2026-05-01"):
        made = _stmt(office, f"https://{office[0].lower()}.house.gov/{n}", day)
        made["member"]["party"] = "D" if office == "A1" else "R"
        return {**made, "title": title, "text": str(n)}
    rows = [held("A1", 1, "One"), held("A1", 2, "ONE!"), held("A1", 3, "One", "2026-05-02"), held("A1", 4, ""), held("A1", 5, ""),
            held("B1", 1, "One"), held("B1", 2, "One"), held("B1", 3, "one")]
    assert office_gaps.second_copies(rows) == {"D": 1, "R": 2, "I": 0}
    html = site.second_copies_html({"D": 195, "R": 256, "I": 0})
    assert "at least 190 Democratic releases, 250 Republican releases and 0 Independent releases" in html
    assert site.esc(public_strings.SECOND_COPIES_GENERAL) in site.office_gaps_html(None)


def test_a_receipt_with_another_items_text_is_off_the_page_from_the_first_build():
    """The evidence file is rebuilt by RUN A. A page built before that run must not show the receipt either."""
    office = {"party": "D", "state": "CA", "date": "2026-02-12"}
    receipts = [{**office, "member": f"Member {n}", "url": f"https://m{n}.house.gov/1"} for n in range(4)]
    record = {"grounded_units": 4, "counts": {"D": 4, "R": 0}, "receipts": receipts, "peak_day": "2026-02-12"}
    before = site.DERIVED
    with tempfile.TemporaryDirectory() as root:
        site.DERIVED = Path(root)
        try:
            assert site.own_text_evidence(record) == record                     # no file, nothing known
            page = Path(root) / "office-gaps.json"
            page.write_text(json.dumps({"shared_text_links": [office_gaps.link_key(receipts[1]["url"])]}), encoding="utf-8")
            got = site.own_text_evidence(record)
            assert [r["member"] for r in got["receipts"]] == ["Member 0", "Member 2", "Member 3"]
            assert got["grounded_units"] == 3 and got["counts"] == {"D": 3, "R": 0} and record["grounded_units"] == 4
        finally:
            site.DERIVED = before
    source = (ROOT / "pipeline" / "site.py").read_text(encoding="utf-8")
    assert source.count("own_text_evidence(") == 3 and source.index("office_gaps.refresh()") < source.index("written = build_site()")


def test_the_figures_are_written_before_the_first_page_and_only_when_stale():
    kept = config.DERIVED, config.STATE, fetch.MIRROR
    with tempfile.TemporaryDirectory() as root:
        config.DERIVED, config.STATE, fetch.MIRROR = (Path(root) / n for n in ("derived", "state", "raw"))
        try:
            assert office_gaps.refresh() is False                               # no restored state: no figures, no crash
            rec = {"url": "https://a.house.gov/1", "date": "2026-05-01", "title": "T", "text": "", "member": {"party": "Democrat"}}
            util.write_jsonl(fetch.MIRROR / "2026-05.jsonl", [rec], gzipped=False)
            util.write_jsonl(config.STATE / "statements.jsonl.gz", [_stmt("A1", "https://a.house.gov/2", "2026-05-01")])
            assert office_gaps.refresh() is True
            made = json.loads((config.DERIVED / "office-gaps.json").read_text(encoding="utf-8"))
            assert made["method_version"] == office_gaps.METHOD_VERSION and made["text_gaps"]["D"]["without_text"] == 1
            assert office_gaps.refresh() is False                               # current: left alone
        finally:
            config.DERIVED, config.STATE, fetch.MIRROR = kept


def test_no_page_claims_a_score_and_the_link_does_not_promise_a_copy():
    about = site.about_body()
    assert "on-script" not in about and "score" not in about.lower()
    assert "archived" not in public_strings.WAYBACK_LINK_LABEL
    source = (ROOT / "pipeline" / "site.py").read_text(encoding="utf-8")
    assert ">archived</a>" not in source


def test_the_stock_phrase_paragraph_states_the_live_thresholds():
    assert "more" not in boilerplate.clean_text("We passed a bill today. ### More real words.").lower()
    assert "public_strings.END_MARK_NOTE" in (ROOT / "pipeline" / "site.py").read_text(encoding="utf-8")
    note = public_strings.STOCK_PHRASE_NOTE
    assert f"{round(config.BOILERPLATE_DF_SHARE_MAX * 100)}%" in note
    assert f"{config.BOILERPLATE_DF_MIN_CONGRESS_DOCS:,} releases" in note
    assert f"and {config.BOILERPLATE_DF_MIN_DOCS} from the party" in note
