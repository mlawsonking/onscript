"""TR-120 (turnover rehearsal, 2026-12-22): what the page and the status say at the year boundary."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from pipeline import brief, collect_notes, config, fetch, public_strings, run_collect, site, util

ROOT = Path(__file__).resolve().parents[1]


def _day() -> dict:
    row = {"ngram": "lower the cost of groceries", "slug": "s", "n": 5, "day_peak": 9, "party": "D",
           "counts": {"D": 9, "R": 0, "I": 0}, "family_counts": {"D": 9, "R": None, "I": None},
           "family_count": 9, "first_seen": {}, "df_weight": 1.0, "series": [1, 9]}
    return {"day": "2027-01-04", "sync_by_party": {"D": [row], "R": []}}


def test_the_columns_promise_a_denominator_only_when_the_rows_carry_one():
    """Past the roster horizon the caucus map is {D: None, R: None}; a day with no audit gives {}."""
    promise = "every count travels with its caucus denominator"
    inside = site.party_columns_table(_day(), set(), 1, {"D": 262, "R": 273})
    assert promise in inside and "of 262" in inside
    for caucus in ({"D": None, "R": None}, {}, None, {"D": 262, "R": None}):
        html = site.party_columns_table(_day(), set(), 1, caucus)
        assert promise not in html
        assert public_strings.NO_DENOMINATOR_CLAUSE in html


def test_a_month_with_no_finished_day_is_a_note_and_any_other_absent_month_is_a_fault():
    assert collect_notes.months_not_started(["2027-01"], "2026-12-31") == ["2027-01"]
    assert collect_notes.months_not_started(["2027-01"], "2027-01-01") == []
    assert collect_notes.months_not_started(["2026-11", "2027-01"], "2026-12-31") == ["2027-01"]
    assert collect_notes.months_not_started(None, "2026-12-31") == []
    assert collect_notes.is_note(collect_notes.month_not_started("2027-01", "2026-12-31"))


def test_pull_range_names_the_months_it_did_not_get():
    old = fetch.source_revision, fetch._fetch_month
    fetch.source_revision = lambda: "f" * 40
    fetch._fetch_month = lambda y, m, _r: (None, None) if (y, m) == (2027, 1) else ([{"id": 1}], {"path": f"{y}-{m}"})
    try:
        _records, stats = fetch.pull_range("2026-11-01", "2027-01-01")
    finally:
        fetch.source_revision, fetch._fetch_month = old
    assert stats["months_missing"] == 1 and stats["missing_months"] == ["2027-01"]


def _collect(product_day: str, missing: list[str]) -> dict:
    """RUN A's manifest around stubbed transport and engine (the X11 pattern)."""
    statement = {"id": "s1", "published_at": product_day, "lane": 1, "member": {"bioguide": "B1", "party": "D"}}
    provenance = {"months_missing": len(missing), "missing_months": missing, "files": []}
    patches = [(fetch, "upstream_freshness", lambda: {"ok": True, "age_hours": 1}),
               (fetch, "pull_range", lambda _s, _e: ([statement], provenance)),
               (fetch, "load_mirror", lambda: [statement]),
               (run_collect.roster, "refresh", lambda *_a, **_k: {}),
               (run_collect.deterministic, "run", lambda *_a, **_k: {
                   "statements": [statement], "focus_day": product_day, "ledger": {},
                   "manifest": {"days_present": [product_day, product_day], "normalize": {}, "phrase_engine": {}}})]
    saved = [(owner, name, getattr(owner, name)) for owner, name, _ in patches]
    derived = config.DERIVED
    with TemporaryDirectory() as td:
        config.DERIVED = Path(td)
        try:
            for owner, name, value in patches:
                setattr(owner, name, value)
            return run_collect.collect(offline=False, start="2026-11-01", end="2027-01-01", focus_day=None,
                                       do_extract=False, reference_day=product_day)["manifest"]
        finally:
            config.DERIVED = derived
            for owner, name, value in saved:
                setattr(owner, name, value)


def test_new_years_day_opens_no_incident_for_a_file_that_cannot_exist_yet():
    """2026-12-01 production: alerts ['1 months missing'], incident open, status page red."""
    manifest = _collect("2026-12-31", ["2027-01"])
    assert not [a for a in manifest["alerts"] if "missing" in a]
    assert any(n.startswith(collect_notes.MONTH_NOT_STARTED) and "2027-01" in n for n in manifest["notes"])
    assert not collect_notes.real_alerts(manifest)


def test_an_absent_month_that_holds_a_finished_day_still_opens_one():
    assert "1 months missing" in _collect("2027-01-01", ["2027-01"])["alerts"]
    assert "1 months missing" in _collect("2026-12-31", ["2026-11", "2027-01"])["alerts"]


def test_the_congress_number_turns_over_on_january_third():
    assert [util.congress_for_date(d) for d in ("2026-12-31", "2027-01-02", "2027-01-03", "2028-12-31")] == [
        119, 119, 120, 120]


def _coverage(today: str, edit=None) -> dict:
    """brief.coverage over the committed symmetry reports up to the day before `today`."""
    derived = config.DERIVED
    with TemporaryDirectory() as td:
        config.DERIVED = Path(td)
        (Path(td) / "symmetry").mkdir()
        (Path(td) / "manifest").mkdir()
        try:
            for path in sorted((ROOT / "data" / "derived" / "symmetry").glob("2026-1*.json")):
                if path.stem < today:
                    row = json.loads(path.read_text(encoding="utf-8"))
                    if edit:
                        edit(row)
                    util.write_json(Path(td) / "symmetry" / path.name, row)
            util.write_json(Path(td) / "manifest" / f"collect-{today}.json",
                            {"source_freshness": {"ok": True, "age_hours": 4.0}})
            return brief.coverage(today)
        finally:
            config.DERIVED = derived


def test_the_brief_does_not_score_a_holiday_against_a_session_weekday():
    """Production read RED on the briefs of 2026-11-26 to 11-29 ("D 1/79=1% R 1/42=2%") for a healthy
    machine; the rehearsal read the same on Monday 2027-01-04 for New Year's Day."""
    for today in ("2026-11-27", "2026-11-28", "2026-11-29", "2026-11-30"):
        row = _coverage(today)
        assert row["status"] != brief.RED, (today, row["note"])
    # On the Friday the walk reaches Tuesday 2026-11-24, the last day a ratio can judge.
    friday = _coverage("2026-11-27")
    assert friday["day"] == "2026-11-24" and "2026-11-26" in friday["skipped_days"]
    assert _coverage("2026-11-30")["status"] == brief.UNKNOWN   # not measured, and never green


def test_a_one_party_break_outside_the_holiday_still_reads_red():
    def silence_r(row):
        if row.get("day") == "2026-12-02":
            row["parties"]["R"]["statements_ingested"] = 1
    assert _coverage("2026-12-03")["status"] == brief.GREEN
    assert _coverage("2026-12-03", silence_r)["status"] == brief.RED
