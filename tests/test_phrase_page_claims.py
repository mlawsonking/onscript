"""A phrase page prints no claim its own evidence contradicts, and no raw id as a name.

On 2026-12-22, 372 phrase pages printed a peak below the count in their own source receipts for the
same day, and 100 of the 276 pages whose record names no corpus start printed a first use later than
one in the corpus. The records below are copied from the committed ones, so a rebuilt record does not
change what is tested; the live checks assert only what must hold for any record (docs/37 rule 3).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from pipeline import config, privacy, site

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _checked_none import checked_none  # noqa: E402

# "the trump administration's": the daily record says 12 on its best day, the receipts ground 40.
UNDERCOUNTED = {
    "schema_version": 1, "ngram": "the trump administration’s", "slug": "6cd624c98e95c190", "n": 3,
    "first_seen": {"date": "2025-01-15", "bioguide": "D000530", "tie": [], "precision": "day", "lane": 1,
                   "corpus_start": "2025-01-01"},
    "peak_units": 12,
    "series": [{"day": "2025-01-22", "D": 2, "R": 0, "I": 0}, {"day": "2025-01-28", "D": 12, "R": 1, "I": 0},
               {"day": "2025-01-29", "D": 5, "R": 0, "I": 0}],
}
EVIDENCE = {"phrases": {"6cd624c98e95c190": {
    "peak_day": "2025-01-28", "grounded_units": 41, "counts": {"D": 40, "R": 1}, "receipts": [
        {"member": name, "party": "D", "state": state, "date": "2025-01-28",
         "url": f"https://example.house.gov/{state}"}
        for name, state in (("Ami Bera", "CA"), ("Becca Balint", "VT"), ("Betty McCollum", "MN"))]}}}
# "to deliver for": an old record that states no corpus start; it named a first office for 2026-06-02
# although the corpus holds the phrase on 2025-01-02.
UNANCHORED = {
    "schema_version": 1, "ngram": "to deliver for", "slug": "512b121127f7cfc4", "n": 3,
    "first_seen": {"date": "2026-06-02", "bioguide": "C001056", "tie": [], "precision": "day"},
    "peak_units": 4,
    "series": [{"day": "2026-06-02", "D": 0, "R": 1, "I": 0}, {"day": "2026-06-03", "D": 3, "R": 0, "I": 0}],
}


def test_a_peak_below_the_pages_own_receipts_is_not_printed():
    page = site.phrase_page_body(UNDERCOUNTED, evidence=EVIDENCE)
    assert "At least 40 Democratic source units on 2025-01-28" in page
    assert "12 independent sources in one day" not in page and "peak 12" not in page      # the line and the chart label
    assert "peak at 12" not in page and "At least one day is undercounted" in page     # its description
    assert "holds no more than 12 for any day, so it undercounts" in page
    assert "The Peak figure above is the largest count" not in page
    # The same record with receipts that agree keeps its peak, its chart label and its explanation.
    agreeing = json.loads(json.dumps(EVIDENCE))
    agreeing["phrases"]["6cd624c98e95c190"]["counts"] = {"D": 12, "R": 1}
    page = site.phrase_page_body(UNDERCOUNTED, evidence=agreeing)
    assert "12 independent sources in one day" in page and "peak 12" in page
    assert "The Peak figure above is the largest count" in page and "undercounts" not in page
    # And with no receipts at all there is nothing to contradict it.
    assert "12 independent sources in one day" in site.phrase_page_body(UNDERCOUNTED, evidence={"phrases": {}})


def test_the_rule_is_the_same_for_both_parties():
    flipped = json.loads(json.dumps(EVIDENCE))
    flipped["phrases"]["6cd624c98e95c190"]["counts"] = {"D": 1, "R": 40}
    assert site.evidence_over_peak("6cd624c98e95c190", 12, flipped) == {
        "party": "R", "count": 40, "day": "2025-01-28"}
    assert site.evidence_over_peak("6cd624c98e95c190", 40, flipped) is None


def test_a_record_that_names_no_corpus_start_makes_no_first_use_claim():
    page = site.phrase_page_body(UNANCHORED, evidence={"phrases": {}})
    assert "Earliest day in this page&rsquo;s record</dt><dd>2026-06-02" in page
    assert "an earlier use is not ruled out" in page
    for claim in ("First recorded in our corpus", "First observed in our corpus", " by member name"):
        assert claim not in page
    anchored = {**UNANCHORED, "first_seen": {**UNANCHORED["first_seen"], "lane": 1,
                                             "corpus_start": "2025-01-01"}}
    with checked_none("to deliver for"):
        assert "First observed in our corpus</dt><dd>2026-06-02" in site.phrase_page_body(
            anchored, evidence={"phrases": {}})
    # Its real state: older releases carry it, so the anchored record names a date and no first office.
    held = site.phrase_page_body(anchored, evidence={"phrases": {}})
    assert "Also used before 2025:" in held and "First observed" not in held


def test_no_live_page_index_row_or_chart_prints_a_contradicted_peak():
    held = site.PHRASE_EVIDENCE["phrases"]
    ceiling = {slug: max(int((row.get("counts") or {}).get(p) or 0) for p in config.COMPOSITE_PARTIES)
               for slug, row in held.items()}
    rows = {row["s"]: row for row in site.phrase_search_index()}
    # The index holds every record that is still tracked and has a day in the public window, and no other. The
    # floor is on the records, whose pages are permanent: the index itself shrinks when a counting rule tightens.
    records = dict(site.phrase_records())
    assert len(records) > 2000
    retired = [slug for slug, data in records.items() if data.get("no_longer_tracked")]
    assert set(rows) == {slug for slug, data in records.items() if not data.get("no_longer_tracked")
                         and site.public_phrase_window(data)["series"] and not privacy.is_suppressed(data["ngram"])}
    for slug, row in rows.items():
        assert row["p"] >= ceiling.get(slug, 0), slug                  # never below the receipts
    flagged = [slug for slug, row in rows.items() if row.get("e")]
    for slug in (flagged[:25] + list(rows)[:25] + retired[:25]):
        page = site.phrase_page_body(json.loads(
            (config.DERIVED / "phrases" / f"{slug}.json").read_text(encoding="utf-8")))
        printed = re.search(r">(\d+) independent sources in one day", page)
        assert not printed or int(printed.group(1)) >= ceiling.get(slug, 0), slug
    exemplars = site.adoption_exemplars(site.phrase_records(), "2026-12-20")
    panel = site.adoption_exemplar_panel(exemplars)
    for party, pick in exemplars.items():
        if pick and site.evidence_over_peak(pick["slug"], pick["peak"], parties=(party,),
                                            since=pick["series"][0]["day"]):
            assert f'Peak {pick["peak"]} offices on {pick["peak_day"]}' not in panel


def test_no_receipt_prints_a_raw_member_id_as_a_name():
    day = json.loads((config.DERIVED / "days" / "2026-09-30.json").read_text(encoding="utf-8"))
    cites = [c for party in ("D", "R") for tp in day["talking_points"][party] for c in tp["citations"]]
    cites[0]["member"] = "G000608"                       # as that day's record stored one senator
    cites[1]["member"] = "Z999999"                       # and one no roster can resolve
    saved, site.ROSTER = site.ROSTER, {"G000608": {"name": "Darline Graham", "party": "R", "state": "SC"}}
    try:
        assert site.cited_member_name(cites[0]) == "Darline Graham"
        assert site.cited_member_name(cites[1]) == "member name unavailable"
        assert site.cited_member_name({"member": "Ben Ray Luján"}) == "Ben Ray Luján"
        for party in ("D", "R"):
            strip = site.receipts_strip(party, day["talking_points"][party], day=day["day"])
            assert not re.search(r">[A-Z]\d{6} ", strip), party
    finally:
        site.ROSTER = saved
