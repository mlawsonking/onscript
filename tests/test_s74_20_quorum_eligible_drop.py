"""S74-20 Package A (R-74.32): the verifier drop rate counts quorum-eligible claims only.

A candidate the clusterer offers with fewer than three carrying families is rejected by the
key-quorum check (REJECT_FAMILY_QUORUM). It stays in the rejection log (R-74.29) and is counted
as a quorum-short candidate; the drop rate is the share of the remaining, quorum-eligible offered
claims the verifier dropped. The all-candidates rate keeps its own name.

The real-days test pins the committed inputs of 2026-11-13..19 as literals (docs/37 rules 2, 3).
"""
from __future__ import annotations

import ast
import inspect

from pipeline import boilerplate, brief, claim_rejections, run_assemble, status_exports

# (published, dropped, logged rejection reasons) per party, copied from assemble-<day>.json
# per_party_llm and days/<day>.json rejected_keys at main 34268602.
WEEK = {
    "2026-11-13": {"D": (0, 1, ["REJECT_FAMILY_QUORUM"]), "R": (0, 0, [])},
    "2026-11-14": {"D": (0, 0, []), "R": (0, 0, [])},
    "2026-11-15": {"D": (0, 0, []), "R": (0, 0, [])},
    "2026-11-16": {"D": (0, 0, []), "R": (0, 0, [])},
    "2026-11-17": {"D": (0, 2, ["REJECT_FAMILY_QUORUM", "REJECT_FAMILY_QUORUM"]), "R": (0, 0, [])},
    "2026-11-18": {"D": (1, 2, ["REJECT_RECEIPT_BINDING", "REJECT_FAMILY_QUORUM"]), "R": (0, 0, [])},
    "2026-11-19": {"D": (4, 1, ["REJECT_FAMILY_QUORUM"]),
                   "R": (3, 2, ["REJECT_RECEIPT_BINDING", "REJECT_FAMILY_QUORUM"])},
}


def _history():
    """Pre-change manifests (no claims_quorum_short) carrying their day record's log in memory,
    the shape status_exports.load_manifest_inputs builds."""
    out = []
    for day, parties in WEEK.items():
        out.append((f"assemble-{day}.json", {
            "day": day,
            "per_party_llm": {p: {"claims_published": v[0], "claims_dropped": v[1]}
                              for p, v in parties.items()},
            "rejected_keys": {p: [{"label": f"x{i}", "reason": r, "member_count": 2}
                                  for i, r in enumerate(v[2])] for p, v in parties.items()},
        }))
    return out


def test_the_owner_agrees_with_the_reason_the_assembler_writes():
    assert claim_rejections.QUORUM_SHORT_REASON == boilerplate.REJECT_FAMILY_QUORUM
    assert run_assemble._reject_reason("x", False, ["key-quorum: 2 distinct families"]) \
        == claim_rejections.QUORUM_SHORT_REASON
    # The count is written where the rejection is logged.
    src = inspect.getsource(run_assemble.assemble)
    assert "claim_rejections.quorum_short_count(rejected)" in src
    assert "claims_quorum_short" in src


def test_the_real_week_of_2026_11_19_under_both_definitions():
    w = status_exports._windowed_drop(_history(), "2026-11-19", 7)
    # Every candidate: 8 of 16 dropped (published 8).
    assert w["all_candidates"]["dropped"] == 8 and w["all_candidates"]["offered"] == 16
    assert w["all_candidates"]["rate"] == 0.5
    # Six of the eight were quorum-short candidates; two quorum-eligible claims were dropped of ten.
    assert w["quorum_short_candidates"] == 6
    assert (w["dropped"], w["offered"], w["rate"]) == (2, 10, 0.2)
    assert w["unclassified_party_days"] == []
    # Ten offered is under the floor: the check reports unknown, it does not turn green.
    assert w["sufficient_volume"] is False


def test_the_two_populations_partition_the_log_for_both_parties():
    for day, parties in WEEK.items():
        for party, (pub, drp, reasons) in parties.items():
            rows = [{"reason": r} for r in reasons]
            counts = claim_rejections.party_counts(
                {"claims_published": pub, "claims_dropped": drp}, rows)
            qs = counts["quorum_short"]
            eligible_offered = pub + drp - qs
            assert eligible_offered + qs == pub + drp, (day, party)
            assert sum(claim_rejections.classify(r) == "eligible" for r in rows) + qs == len(rows)
            assert 0 <= drp - qs <= eligible_offered


def test_a_day_without_a_log_is_counted_under_the_old_definition_and_named():
    hist = [("assemble-2026-07-16.json", {"day": "2026-07-16", "per_party_llm": {
        "D": {"claims_published": 8, "claims_dropped": 2}, "R": {"claims_published": 1, "claims_dropped": 0}}})]
    w = status_exports._windowed_drop(hist, "2026-07-16", 1)
    assert w["unclassified_party_days"] == ["2026-07-16 D"]
    assert (w["dropped"], w["offered"]) == (2, 11) == (w["all_candidates"]["dropped"],
                                                         w["all_candidates"]["offered"])
    # A new manifest carries the count itself and needs no log.
    new = [("assemble-2026-12-01.json", {"day": "2026-12-01", "per_party_llm": {
        "D": {"claims_published": 2, "claims_dropped": 3, "claims_quorum_short": 2},
        "R": {"claims_published": 1, "claims_dropped": 0, "claims_quorum_short": 0}}})]
    w = status_exports._windowed_drop(new, "2026-12-01", 1)
    assert (w["dropped"], w["offered"], w["quorum_short_candidates"]) == (1, 4, 2)


def test_the_status_check_and_the_brief_read_the_same_definition():
    model = status_exports.build_status({"assemble": {"day": "2026-11-19"}}, _history(), [],
                                        now="2026-11-20T00:00:00Z")
    check = next(c for c in model["checks"] if c["id"] == "verifier_drop")
    assert (check["dropped"], check["offered"], check["quorum_short_candidates"]) == (2, 10, 6)
    assert check["all_candidates"]["rate"] == 0.5
    assert "quorum-eligible" in check["definition"]
    assert "claim_rejections.party_counts" in inspect.getsource(brief.verifier_drop)
    tree = ast.parse(inspect.getsource(status_exports._windowed_drop).lstrip())
    assert any(isinstance(n, ast.Attribute) and n.attr == "party_counts" for n in ast.walk(tree))
