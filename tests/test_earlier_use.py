"""A phrase in our releases from before 2025 is never presented as new, and no office is named as first for
it (docs/43 rows 1, 2, 5, 8, 11, 12). $0, no network."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from pipeline import build, config, distill, earlier_use, office_gaps, post_bluesky, public_strings, site, verify  # noqa: E402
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
    assert "Also used before 2025: 1,212 releases we hold, the earliest dated 2009-03-04." in held
    assert public_strings.EARLIER_USE_NONE in none
    assert public_strings.EARLIER_USE_UNCHECKED in new
    for page in (held, new):
        assert "first observed office" not in page and "First observed" not in page
        assert f"<dt>{public_strings.FIRST_DAY_LABEL}</dt><dd>2025-03-04</dd>" in page
    assert "first observed office" in none
    for page in (held, none, new):
        assert "first ever" not in page.lower() and "later phase" not in page
    one = earlier_use.held_sentence({"state": "held", "releases": 1, "earliest": "2023-03-16"})
    assert one == "Also used before 2025: 1 release we hold, dated 2023-03-16."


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
    supplied = {**stats, "top_phrase": {**stats["top_phrase"], "first_sayer": "Tom Cole"}}
    assert verify.verify_daily_line({"composite": line}, "{}", stats=supplied)[0]
    other = {**stats, "top_phrase": {**stats["top_phrase"], "first_sayer": "Ted Lieu"}}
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
        assert "(also used before 2025: 1,212 releases we hold, the earliest dated 2009-03-04)." in _receipts(HELD)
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


def test_the_builder_counts_as_the_live_counter_does():
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        month = Path(folder) / "2012-06.jsonl"
        base = {"date": "2012-06-05", "member": {"party": "Republican"}}
        rows = [
            {**base, "url": "https://a.house.gov/1", "text": "We will lower the gas tax now."},
            {**base, "url": "https://a.house.gov/1", "text": "We will lower the gas tax now."},      # same release
            {**base, "url": "https://b.house.gov/2", "text": "Lower the gas\ntax. Today’s plan works. Lower the gas tax."},
            {**base, "url": "https://c.house.gov/3", "text": "We lower the gas. Tax cuts follow."},  # across sentences
            {**base, "url": "https://d.house.gov/4", "text": "Originally published in X. Lower the gas tax."},
            {**base, "url": "https://e.house.gov/5", "text": "Lower the gas tax.", "member": {}},
            {**base, "url": "https://f.house.gov/6", "text": "Lower the gas tax.", "date": "2025-01-01"},
        ]
        month.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        build_earlier_use._init(["lower the gas tax", "today's plan works"])
        found = build_earlier_use.scan_month(str(month))
    assert [r[3] for r in found] == [["lower the gas tax"], ["lower the gas tax"],
                                     ["lower the gas tax", "today's plan works"], []]
    assert found[0][0] == found[1][0]                 # one id, so scan() counts it once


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
    ], ROSTER)
    assert record["through"] == "2027-01-02"
    got = {p: (r["offices"], [m["name"] for m in r["none_held"]]) for p, r in record["parties"].items()}
    assert got == {"D": (2, ["Left Early"]), "R": (2, ["No Releases"]), "I": (0, [])}
    html = site.office_gaps_html(record)
    assert "1 of 2 Democratic offices, 1 of 2 Republican offices and 0 of 0 Independent offices" in html
    assert "2 releases from sites" in html and "The earliest is dated 2026-09-30." in html
    assert "We cannot tell whether an office published nothing" in html and "silent" not in html
    general = site.office_gaps_html(None)
    assert public_strings.OFFICE_GAPS_GENERAL in general and "None" not in general and "0 of" not in general


def test_no_page_claims_a_score_and_the_link_does_not_promise_a_copy():
    about = site.about_body()
    assert "on-script" not in about and "score" not in about.lower()
    assert "archived" not in public_strings.WAYBACK_LINK_LABEL
    source = (ROOT / "pipeline" / "site.py").read_text(encoding="utf-8")
    assert ">archived</a>" not in source


def test_the_stock_phrase_paragraph_states_the_live_thresholds():
    note = public_strings.STOCK_PHRASE_NOTE
    assert f"{round(config.BOILERPLATE_DF_SHARE_MAX * 100)}%" in note
    assert f"{config.BOILERPLATE_DF_MIN_CONGRESS_DOCS:,} releases" in note
    assert f"and {config.BOILERPLATE_DF_MIN_DOCS} from the party" in note
