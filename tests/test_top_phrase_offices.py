"""The top phrase's "used by N of us" is offices, not ledger units (ruled 2026-12-23).

Found 2026-12-24: PR 7 moved claims to offices, but the most synchronized phrase still printed the
ledger's unit count, where a joint release counts once. Real statements from the day record pinned in
tests/fixtures/audit_a_real_days.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from pipeline import phrases, post_bluesky, site, status_exports

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "audit_a_real_days.json").read_text(encoding="utf-8"))


def _row(case: dict) -> dict:
    statements = [dict(s, syndicated=False) for s in case["statements"]]
    units = {phrases._unit_key(s) for s in statements}
    row = {"ngram": case["label"], "party": case["party"], "day_peak": len(units),
           "counts": {case["party"]: len(units)}}
    phrases.attach_offices([row], statements)
    return row


def test_a_joint_release_counts_every_office_that_issued_it():
    case = FIXTURE["claims"]["2026-12-17-D"]
    row = _row(case)
    offices = {s["member"]["bioguide"] for s in case["statements"]}
    assert row["offices"] == row["office_counts"]["D"] == len(offices) == 20
    assert row["day_peak"] == 19          # ranking still reads units


def test_one_office_in_several_joint_releases_counts_once():
    case = FIXTURE["claims"]["2026-11-20-D"]
    row = _row(case)
    assert (row["day_peak"], row["offices"]) == (3, 2)


def test_lane_two_and_syndicated_statements_never_count():
    base = {"text": "we will protect rural health care today.", "published_at": "2026-12-17"}
    rows = [{"ngram": "protect rural health", "party": "D"}]
    phrases.attach_offices(rows, [
        {**base, "id": "1", "lane": 1, "member": {"bioguide": "A1", "party": "D"}},
        {**base, "id": "2", "lane": 2, "member": {"bioguide": "A2", "party": "D"}},
        {**base, "id": "3", "lane": 1, "syndicated": True, "member": {"bioguide": "A3", "party": "D"}},
        {**base, "id": "4", "lane": 1, "member": {"bioguide": "A4", "party": "R"}}])
    assert rows[0]["offices"] == 1 and rows[0]["office_counts"]["R"] == 1


def test_every_reader_prints_offices_and_old_records_still_render():
    new = {"ngram": "to the president's desk", "slug": "x", "party": "D", "day_peak": 15, "offices": 21,
           "counts": {"D": 15, "R": 3}, "office_counts": {"D": 21, "R": 4}, "velocity": 1.0, "series": []}
    old = {k: v for k, v in new.items() if k not in ("offices", "office_counts")}
    for row, shown, hidden in ((new, "21", "15"), (old, "15", "21")):
        column = site._party_column("D", [row], set(), 0, 262)
        assert f'<span class="pcount">{shown}</span>' in column and hidden not in column
        line = status_exports.phrases_csv([("2026-12-17", {"top_synchronized": [row]})]).decode().splitlines()[1]
        assert f",{shown}," in line and f",{hidden}," not in line
    source = Path(post_bluesky.__file__).read_text(encoding="utf-8")
    assert '{top.get("offices", top.get("day_peak"))} of us' in source


def test_an_office_is_counted_when_a_name_follows_the_phrase():
    """Audit D, 2026-12-16: the person-name hold read "the 120th Congress. Whitehouse" as a name, so the
    Democratic line would have printed 17 offices where 21 used the phrase."""
    texts = ["She will serve in the 120th Congress. Whitehouse is the ranking member.",
             "The bill returns in the 120th Congress.", "We will fight in the 120th Congress. Smith said so."]
    statements = [{"id": f"s{i}", "lane": 1, "syndicated": False, "text": text,
                   "member": {"bioguide": f"D{i:06d}", "party": "D"}} for i, text in enumerate(texts)]
    row = {"ngram": "the 120th congress", "party": "D"}
    phrases.attach_offices([row], statements)
    assert row["offices"] == 3


def test_the_post_names_a_phrase_only_with_three_offices_and_never_quotes_the_measured_key():
    from pipeline import post_bluesky
    def row(ngram, offices):
        return {"ngram": ngram, "party": "D", "day_peak": 5, "offices": offices, "family_count": 5,
                "first_seen": {"date": "2026-12-01"}}
    day = {"day": "2026-12-16", "daily_lines": {"D": {"composite": "We speak today."}},
           "top_synchronized": [row("protect rural hospital funding", 2), row("lower prescription drug prices", 4)]}
    text = "\n".join(post_bluesky.build_thread("2026-12-16", "D", day))
    assert "rural hospital" not in text
    assert "Most synchronized: lower prescription drug prices — 4 of us" in text
