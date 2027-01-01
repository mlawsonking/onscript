"""The July correction note sits beside the claim it is about, not beside whatever has the same position."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline import site  # noqa: E402

DAYS = ROOT / "data" / "derived" / "days"


def _notes(day: str, party: str) -> dict[str, bool]:
    data = json.loads((DAYS / f"{day}.json").read_text(encoding="utf-8"))
    line = data["daily_lines"][party]
    stats = line["stats"]
    rows = stats["selected_claims"] if "selected_claims" in stats else stats.get("talking_points") or []
    shown = site.corrected_line(party, data)[1] or []
    html = site.receipts_strip(party, shown, stats_talking_points=rows, day=day)
    blocks = html.split('<div class="receipt">')[1:]
    return {tp["label"]: "claim-correction" in block for tp, block in zip(shown, blocks)}


# Claims that matching by position marked by mistake. All three receipts of each contain the phrase.
MISPLACED = (
    ("2026-07-14", "D", "nsf regional innovation engines"),
    ("2026-07-14", "D", "of a pact act lease"),
    ("2026-07-15", "D", "israel\u2019s right to exist"),
    ("2026-07-15", "R", "to the united states"),
    ("2026-07-16", "D", "on the house floor"),
    ("2026-07-16", "D", "and related programs appropriations act"),
    ("2026-07-23", "D", "war powers resolution to end"),
)


def test_the_misplaced_notes_are_gone_from_the_stored_days():
    for day, party, label in MISPLACED:
        notes = _notes(day, party)
        assert label in notes, (day, party, label)
        assert not notes[label], (day, party, label)


def test_the_notes_that_belong_are_kept():
    """July 14 R: the quotes or sources of all three do not match their phrase, and all three stay marked."""
    assert list(_notes("2026-07-14", "R").values()) == [True, True, True]
    assert _notes("2026-07-14", "D")["attorney general todd blanche"]


def test_a_claim_outside_the_line_is_judged_by_its_receipts():
    cite = lambda text: {"quote": text}
    bad = {"label": "alpha beta", "citations": [cite("alpha beta"), cite("alpha beta"), cite("gamma")]}
    good = {"label": "alpha beta", "citations": [cite("say alpha beta")] * 3}
    assert site._stored_claim_binding_fails(bad, None, "2026-07-14")
    assert not site._stored_claim_binding_fails(good, None, "2026-07-14")
    assert not site._stored_claim_binding_fails(bad, None, "2026-08-14")


def test_a_removed_claim_does_not_shift_the_notes():
    rows = [{"label": "alpha"}, {"label": "beta"}, {"label": "gamma"}]
    assert site._stat_claim_for({"label": "gamma"}, 1, rows) is rows[2]
    assert site._stat_claim_for({"label": "delta"}, 0, rows) is None


def test_a_claim_id_wins_and_old_rows_without_either_field_keep_their_place():
    rows = [{"claim_id": "x", "label": "same"}, {"claim_id": "y", "label": "same"}]
    assert site._stat_claim_for({"claim_id": "y", "label": "same"}, 0, rows) is rows[1]
    bare = [{"quote": "a"}, {"quote": "b"}]
    assert site._stat_claim_for({"label": "z"}, 1, bare) is bare[1]
    assert site._stat_claim_for({"label": "z"}, 5, bare) is None
