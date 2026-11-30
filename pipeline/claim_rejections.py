"""Which logged claim rejections are verifier findings (S74-20 Package A, R-74.32).

The clusterer offers a group once its fragments span three source units, named by its most-carried
phrase. When fewer than SYNC_MIN_MEMBERS families carry that phrase, the verifier's key-quorum check
rejects it (REJECT_FAMILY_QUORUM). Such a candidate could never be published: its rejection is a fact
about how candidates are enumerated, not a verifier finding about a claim. It stays in the rejection
log exactly as before (R-74.29) and is counted here under its own label, `quorum_short`.

"Verifier drop rate" is the share of QUORUM-ELIGIBLE offered claims the verifier dropped:
    eligible offered = published + dropped - quorum_short
    eligible dropped = dropped - quorum_short
The all-candidates rate (dropped over published + dropped) is kept beside it under its own name.

One owner, read by run_assemble (writing the count into the manifest at the point the rejection is
logged), status_exports and brief (reading it, or classifying a committed day record's
`rejected_keys` for days written before the count existed). Stdlib only.
"""
from __future__ import annotations

QUORUM_SHORT = "quorum_short"
ELIGIBLE = "eligible"
# The reason code run_assemble._reject_reason gives a key-quorum failure (boilerplate.py owns the
# string; tests hold the two equal).
QUORUM_SHORT_REASON = "REJECT_FAMILY_QUORUM"
# Date the definition changed (R-74.32). Public text names it.
DEFINITION_CHANGED = "2026-11-30"


def classify(row: dict) -> str:
    """One logged rejection -> "quorum_short" or "eligible"."""
    return QUORUM_SHORT if (row or {}).get("reason") == QUORUM_SHORT_REASON else ELIGIBLE


def quorum_short_count(rows) -> int:
    return sum(1 for row in rows or [] if isinstance(row, dict) and classify(row) == QUORUM_SHORT)


def party_counts(party_row: dict, rejected_rows=None) -> dict:
    """{published, dropped, quorum_short, classified} for one party-day.

    `quorum_short` comes from the manifest's `claims_quorum_short` when present, else from the day
    record's logged rejections. When neither exists (days before the log, 2026-07-13 to 07-17) it is
    None and `classified` is False: the caller counts that party-day under the old definition and
    says so. Published/dropped are None when the manifest does not carry them (unmeasured)."""
    row = party_row or {}
    pub, drp = row.get("claims_published"), row.get("claims_dropped")
    if not isinstance(pub, int) or not isinstance(drp, int):
        return {"published": None, "dropped": None, "quorum_short": None, "classified": False}
    qs = row.get("claims_quorum_short")
    if not isinstance(qs, int) and rejected_rows is not None:
        qs = quorum_short_count(rejected_rows)
    if drp == 0:
        qs = qs if isinstance(qs, int) else 0
    classified = isinstance(qs, int)
    return {"published": pub, "dropped": drp, "quorum_short": min(qs, drp) if classified else None,
            "classified": classified}
