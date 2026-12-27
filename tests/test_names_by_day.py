"""A phrase that is an official name on the day is not that day's most synchronized phrase.

"and national security" is ordinary wording over the Congress (a name in 15% of its releases) and was the
Farm, Food, and National Security Act in 68 of 77 on 2026-12-11. The titles come from the committed index.
"""
from __future__ import annotations

import inspect

from pipeline import build, config, nomenclature, post_bluesky, public_strings

DAY = "2026-12-11"
PHRASE = "and national security"
TITLE = "Today the House passed the Farm, Food, and National Security Act of 2026 for our growers."
PLAIN = "The bill protects jobs and national security for years to come."


def _st(i, text, party="D"):
    return {"id": f"s{party}{i}", "text": text, "published_at": DAY, "congress": 119, "lane": 1,
            "syndicated": False, "url": f"https://x{i}.house.gov/a", "member": {"bioguide": f"{party}{i:06d}", "party": party}}


def _row(ngram, party, offices):
    return {"ngram": ngram, "slug": build.phrase_slug(ngram), "party": party, "day_peak": offices, "offices": offices,
            "counts": {party: offices}, "office_counts": {party: offices}, "listed_for": [party],
            "family_counts": {party: offices}, "family_count": offices, "velocity": 1.0, "series": []}


def _pick(statements, party="D"):
    rows = build.attach_day_names([_row(PHRASE, party, 35), _row("farmers and ranchers", party, 22)], statements, DAY)
    return rows, build.most_synchronized(rows, party, DAY, "daily_line")["ngram"]


def test_a_phrase_that_is_a_title_that_day_is_passed_over():
    assert nomenclature.is_nomenclature(PHRASE, 119) is None        # the whole-Congress rule alone lets it lead
    rows, best = _pick([_st(i, TITLE) for i in range(8)] + [_st(20 + i, PLAIN) for i in range(2)])
    assert rows[0]["name_day"] == {"docs": 10, "name_docs": 8}      # exactly the threshold
    assert config.NOMENCLATURE_RATIO_MIN == 0.80
    assert best == "farmers and ranchers"
    assert len(rows) == 2 and rows[0]["counts"] == {"D": 35}        # still in the table, still counted


def test_below_the_threshold_it_is_a_message():
    assert _pick([_st(i, TITLE) for i in range(7)] + [_st(20 + i, PLAIN) for i in range(3)])[1] == PHRASE
    rows, best = _pick([_st(i, PLAIN) for i in range(5)])
    assert best == PHRASE and "name_day" not in rows[0]


def test_one_plain_use_makes_the_release_a_message():
    assert nomenclature.day_counts([PHRASE], [_st(1, TITLE + " " + PLAIN), _st(2, TITLE)], 119) == {PHRASE: (2, 1)}


def test_the_day_is_judged_over_both_parties_together():
    """Seven Democratic titles and three Republican plain uses are one measurement, 7 of 10, for both."""
    day = [_st(i, TITLE, "D") for i in range(7)] + [_st(20 + i, PLAIN, "R") for i in range(3)]
    assert _pick(day, "D")[1] == _pick(day, "R")[1] == PHRASE
    assert "party" not in inspect.signature(nomenclature.day_counts).parameters


def test_the_post_reads_what_the_line_read():
    rows, _ = _pick([_st(i, TITLE) for i in range(9)])
    record = {"day": DAY, "sync_by_party": {"D": rows}, "daily_lines": {"D": {
        "composite": "We said this.", "generator": "deterministic", "stats": {}}}}
    text = "\n".join(post_bluesky.build_thread(DAY, "D", record))
    assert "Most synchronized: farmers and ranchers" in text


def test_the_public_text_states_the_threshold_in_use():
    assert f"{config.NOMENCLATURE_RATIO_MIN:.0%}" in public_strings.NAMED_THAT_DAY_NOTE
