"""Audit 2026-12-22, job A: claim counts and phrase pages, tested on real published days.

docs/37 rule 2: production-shaped tests from real committed artifacts. The day records and phrase
pages are read at a pinned commit (docs/37 rule 3; origin/main when the audit ran), and the source
statements come from tests/fixtures/audit_a_real_days.json, cut from the public 2026-12-21
data-latest release with statement text reduced to the exact spans that carry each phrase.

Every test here except the two marked SALT fails on that commit's code and passes on this branch.
The SALT tests reach privacy.is_suppressed, which needs the CI-only PRIVACY_SALT secret.
"""
from __future__ import annotations

import json
import tempfile
from copy import deepcopy
from pathlib import Path

from pipeline import boilerplate, build, cluster, contracts, phrase_evidence, run_assemble, verify
from pipeline.phrase_window import public_phrase_window
from tests._pinned import pinned_day, pinned_json

AUDIT_PIN = "21a07cfdcd3e7366d4c5e640e1b6525608d9600d"
FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "audit_a_real_days.json").read_text(encoding="utf-8"))


def _case(key: str, *, before_assembly: bool = True) -> tuple[dict, list[dict], dict]:
    case = FIXTURE["claims"][key]
    rows = [deepcopy(s) for s in case["statements"]]
    if before_assembly:
        rows = [s for s in rows if (s.get("observed_at") or "") <= case["assemble_generated_at"]]
    return case, rows, {s["id"]: s for s in rows}


def _published_claim(key: str) -> dict:
    case = FIXTURE["claims"][key]
    day = pinned_day(case["day"], AUDIT_PIN)
    return next(tp for tp in day["talking_points"][case["party"]] if tp["label"] == case["label"])


def _full_text_claim(key: str) -> tuple[dict, dict]:
    """The claim as the branch's cluster_day binds it: every carrying statement of the party-day."""
    case, rows, by_id = _case(key)
    support = [s for s in rows if boilerplate.contains_gram(s["text"], case["label"])]
    offices = {s["member"]["bioguide"] for s in support}
    legacy = {
        "id": f"{case['day']}-{case['party']}-00", "party": case["party"], "day": case["day"],
        "label": case["label"], "member_count": len(offices),
        "statements": sorted(s["id"] for s in support),
        "fragments": [{"statement": s["id"], "text": f} for s in support for f in s.get("fragments", [])],
    }
    return contracts.canonical_claim(legacy, by_id), by_id


def _roster(by_id: dict) -> dict:
    return {s["member"]["bioguide"]: {"name": s["member"]["name"], **s["member"]} for s in by_id.values()}


# --------------------------------------------------------------------------- claim counts


def test_2026_12_17_d_printed_12_where_19_offices_carried_the_phrase():
    published = _published_claim("2026-12-17-D")
    assert published["member_count"] == 12                       # what the line printed
    claim, by_id = _full_text_claim("2026-12-17-D")
    ok, reasons = verify.verify_talking_point(claim, by_id, require_contract=True)
    assert ok, reasons
    assert claim["member_count"] == 19
    assert claim["counts"] == {"offices": 19, "publications": 23, "families": 22, "support_units": 18}
    # Three of the 19 offices wrote the straight apostrophe; they are the same phrase.
    straight = {s["member"]["bioguide"] for s in by_id.values() if "president's" in s["text"].lower()}
    assert len(straight) == 3 and straight <= set(claim["office_ids"])


def test_every_release_the_2026_12_17_d_count_missed_was_at_the_five_fragment_cap():
    published = set(_published_claim("2026-12-17-D")["statements"])
    claim, by_id = _full_text_claim("2026-12-17-D")
    missed = [by_id[sid] for sid in claim["statements"] if sid not in published]
    assert len(missed) == 8
    # Every missed release had already hit extract.py's five-fragment cap. The two that did keep a
    # fragment carrying the phrase spelled it with the straight apostrophe, which the old count
    # treated as a different word.
    assert all(s["fragments_at_cap"] for s in missed)
    with_fragment = [s for s in missed if s["fragments"]]
    assert len(with_fragment) == 2
    assert all("president's" in f.lower() for s in with_fragment for f in s["fragments"])


def test_cluster_support_is_the_full_text_of_the_party_day():
    for key, offices in (("2026-12-17-D", 19), ("2026-12-11-R", 9)):
        case, rows, by_id = _case(key)
        published = _published_claim(key)
        support = cluster.support_for(case["label"], cluster.support_index(rows))
        assert set(published["statements"]) < support                     # the old set was a subset
        assert len({by_id[sid]["member"]["bioguide"] for sid in support}) == offices


def test_2026_12_11_r_printed_3_where_9_offices_carried_the_phrase_before_assembly():
    assert _published_claim("2026-12-11-R")["member_count"] == 3
    claim, by_id = _full_text_claim("2026-12-11-R")
    assert verify.verify_talking_point(claim, by_id, require_contract=True)[0]
    assert claim["counts"]["offices"] == 9
    _case_all, rows_all, _ = _case("2026-12-11-R", before_assembly=False)
    assert len({s["member"]["bioguide"] for s in rows_all}) == 10   # one more office arrived later


def test_2026_11_20_d_two_offices_are_refused_by_the_office_quorum():
    published = _published_claim("2026-11-20-D")
    assert published["counts"]["offices"] == 2 and published["counts"]["support_units"] == 3
    _case_, _rows, by_id = _case("2026-11-20-D", before_assembly=False)
    claim = contracts.canonical_claim(
        {"id": published["id"], "label": published["label"], "member_count": 2,
         "statements": published["statements"], "fragments": published["fragments"]}, by_id)
    ok, reasons = verify.verify_talking_point(claim, by_id)
    assert not ok
    assert any(r.startswith("office-quorum: 2 distinct offices") for r in reasons), reasons
    assert run_assemble._reject_reason(claim["label"], ok, reasons) == boilerplate.REJECT_OFFICE_QUORUM


def test_2026_07_27_d_two_offices_are_refused_by_the_office_quorum():
    published = _published_claim("2026-07-27-D")
    assert len({c["office_id"] for c in published["citations"]}) == 2      # three receipts, two offices
    claim, by_id = _full_text_claim("2026-07-27-D")
    ok, reasons = verify.verify_talking_point(claim, by_id)
    assert not ok and any(r.startswith("office-quorum") for r in reasons), reasons


def test_2026_10_15_d_receipts_must_come_from_three_offices():
    published = _published_claim("2026-10-15-D")
    assert len(published["citations"]) == 3
    assert len({c["office_id"] for c in published["citations"]}) == 2      # one office cited twice
    claim, by_id = _full_text_claim("2026-10-15-D")
    cites = run_assemble._citations(claim, by_id, _roster(by_id))
    assert len({c["office_id"] for c in cites}) == len(cites)
    # Only two offices have an extracted fragment carrying the phrase, so the claim cannot bind
    # three receipts and _screen_talking_points refuses it (REJECT_RECEIPT_BINDING).
    assert len(cites) == 2


# --------------------------------------------------------------------------- phrase pages


def _phrase(key: str) -> dict:
    return FIXTURE["phrases"][key]


def test_the_sweep_rewrites_a_stale_page_and_its_first_recorded_date():
    entry = _phrase("0531696da86cfe01")
    stale = pinned_json("data/derived/phrases/0531696da86cfe01.json", AUDIT_PIN)
    assert stale["first_seen"]["date"] == "2026-06-02"                     # what the page printed
    assert entry["ledger_entry"]["first_seen"]["date"] == "2025-01-09"      # earliest use on record
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        (out / "phrases").mkdir()
        (out / "phrases" / "0531696da86cfe01.json").write_text(json.dumps(stale), encoding="utf-8")
        summary = build.build_derived([], {entry["ngram"]: entry["ledger_entry"]}, {}, out,
                                      focus_day="2027-01-04", coverage={})
        page = json.loads((out / "phrases" / "0531696da86cfe01.json").read_text(encoding="utf-8"))
    assert summary["phrase_pages_refreshed"] == 1
    assert page == build.phrase_page(entry["ngram"], entry["ledger_entry"])
    assert page["first_seen"]["date"] == "2025-01-09"
    first_series_day = public_phrase_window(page)["first_day"]
    assert page["first_seen"]["date"] <= first_series_day


def test_evidence_and_the_rebuilt_page_agree_on_the_peak_day():
    entry = _phrase("00362dc106d4310f")
    page = pinned_json("data/derived/phrases/00362dc106d4310f.json", AUDIT_PIN)
    evidence = pinned_json("data/derived/phrase-evidence.json", AUDIT_PIN)["phrases"]["00362dc106d4310f"]
    window = public_phrase_window(page)
    # The published contradiction: the page (last written when the phrase surfaced) says 3, the
    # evidence rebuilt from later statements says 4.
    assert (window["peak_units"], evidence["counts"]["D"]) == (3, 4)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        (out / "phrases").mkdir()
        (out / "phrases" / "00362dc106d4310f.json").write_text(json.dumps(page), encoding="utf-8")
        build.build_derived([], {entry["ngram"]: entry["ledger_entry"]}, {}, out,
                            focus_day="2027-01-04", coverage={})
        fresh = json.loads((out / "phrases" / "00362dc106d4310f.json").read_text(encoding="utf-8"))
    fresh_window = public_phrase_window(fresh)
    row = entry["ledger_entry"]["daily"][fresh_window["peak_day"]]
    counted = {str(phrase_evidence._unit_key(s)) for s in entry["peak_day_statements"]
               if s["member"]["party"] == "D"
               and boilerplate.contains_gram(s["text"], entry["ngram"])
               and phrase_evidence.ledger_counted(s, row, "D")}
    assert fresh_window["peak_day"] == evidence["peak_day"]
    assert len(counted) == row["D"] == fresh_window["peak_units"] == 4


# --------------------------------------------------------------------------- SALT (CI only)


def test_salt_cluster_day_counts_2026_12_17_d_from_full_text():
    """SALT: cluster_day screens candidate phrases through privacy.is_suppressed."""
    case, rows, by_id = _case("2026-12-17-D")
    annotated = [{"text": f, "topics": [], "statement": s["id"], "joint_group": s.get("joint_group"),
                  "bioguide": s["member"]["bioguide"], "source_text": s["text"]}
                 for s in rows for f in s.get("fragments", [])]
    tps = cluster.cluster_day("D", case["day"], annotated, statements_by_id=by_id, day_statements=rows)
    tp = next(tp for tp in tps if boilerplate.fold_token(tp["label"]) == boilerplate.fold_token(case["label"])
              or case["label"] in tp["label"])
    offices = {by_id[sid]["member"]["bioguide"] for sid in tp["statements"]}
    assert tp["member_count"] == len(offices) == len({
        s["member"]["bioguide"] for s in rows if boilerplate.contains_gram(s["text"], tp["label"])})
    if tp["label"] == case["label"]:
        assert tp["member_count"] == 19


def test_salt_build_one_is_bound_to_the_ledger_row():
    """SALT: _build_one screens every receipt through privacy.is_suppressed."""
    entry = _phrase("00362dc106d4310f")
    row = entry["ledger_entry"]["daily"][entry["peak_day"]]
    rmap = {s["member"]["bioguide"]: s["member"] for s in entry["peak_day_statements"]}
    record = phrase_evidence._build_one(entry["ngram"], entry["peak_day"], entry["peak_day_statements"],
                                        rmap, ledger_row=row)
    assert record["counts"]["D"] <= row["D"]
    assert record["page_counts"] == {"D": row.get("D", 0), "R": row.get("R", 0)}
