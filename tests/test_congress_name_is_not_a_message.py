"""The name of a Congress is an official name. It led six Daily Lines in December 2026 as if it were a message."""
from __future__ import annotations

import json

from pipeline import build, config, eligibility


def _cls(phrase, day="2027-01-05", **kw):
    return eligibility.classify_phrase(phrase, day=day, **kw)


def test_a_phrase_that_only_names_a_congress_is_a_name():
    for phrase in ("the 120th congress", "for the 120th congress", "in the 119th congress", "of the 101st congress",
                   "the 120th congress and", "For the 120th Congress", "the 120th congress's"):
        for families in (None, 1, 12):
            got = _cls(phrase, family_count=families)
            assert got["surface_class"] == "nomenclature" and not got["surface_eligible"], (phrase, families)
            assert got["classifier"]["rule"] == "congress-name-only"


def test_any_other_word_keeps_a_phrase_out_of_the_rule():
    for phrase in ("leadership for the 120th congress", "republicans in congress", "a do nothing congress",
                   "the 120th airlift wing", "act of congress", "120th congress will deliver"):
        assert _cls(phrase, family_count=5)["classifier"]["rule"] != "congress-name-only", phrase
    assert _cls("republicans in congress", family_count=5)["surface_class"] == "message"


def test_the_published_lines_that_led_with_it_would_not_today():
    """Real committed days: the claims those lines carried are names under the rule."""
    seen = 0
    for day, party in (("2026-12-02", "D"), ("2026-12-03", "D"), ("2026-12-07", "R"), ("2026-12-08", "R"),
                       ("2026-12-09", "D"), ("2026-12-16", "D")):
        record = json.loads((config.DERIVED / "days" / f"{day}.json").read_text(encoding="utf-8"))
        labels = [c.get("label") or "" for c in record["talking_points"][party]]
        named = [label for label in labels if _cls(label, day)["classifier"]["rule"] == "congress-name-only"]
        assert named, (day, party, labels)
        seen += len(named)
    assert seen >= 6


def test_both_parties_lose_it_as_the_most_synchronized_phrase_and_keep_the_next_one():
    def row(ngram, n):
        return {"ngram": ngram, "party": "D", "counts": {"D": n, "R": n}, "office_counts": {"D": n, "R": n},
                "family_counts": {"D": n, "R": n}, "offices": n, "day_peak": n}
    rows = [row("the 120th congress", 78), row("lower the cost of groceries", 9)]
    for party in ("D", "R"):
        best = build.most_synchronized(rows, party, "2027-01-04", "daily_line")
        assert (best["ngram"], best["offices"]) == ("lower the cost of groceries", 9)
