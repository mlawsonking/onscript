"""Findings 2, 9, 13 and 14 of the 2026-12-25 review: what is counted, what is named, what the feed says."""
from __future__ import annotations

import json

from pipeline import build, config, distill, phrases, post_bluesky, public_strings, site

DAY = "2026-12-11"


def _st(i, text, party="D"):
    return {"id": f"s{party}{i}", "text": text, "published_at": DAY, "congress": 119, "lane": 1, "precision": "day",
            "syndicated": False, "url": f"https://x{i}.house.gov/a", "document_family": {"family_id": f"f{party}{i}"},
            "member": {"bioguide": f"{party}{i:06d}", "party": party}}


def _ledger(plain, capitalised, party="D"):
    rows = [_st(i, "Today we passed the farm bill with help.", party) for i in range(plain)]
    rows += [_st(100 + i, "Today we passed The Farm Bill with help.", party) for i in range(capitalised)]
    return phrases.PhraseEngine().build(rows)


def test_a_capitalised_use_counts_once_the_phrase_may_be_listed():
    row = _ledger(3, 4)["the farm bill"]["daily"][DAY]
    assert row["D"] == 7 and len(row["members_D"]) == 7
    assert row["shown_D"] == phrases.shown_count(row, "D") == 3


def test_capitalised_uses_alone_never_list_a_phrase():
    """Two capitalised words may be a private person's name, so they cannot reach the threshold."""
    assert "the farm bill" not in _ledger(2, 9)
    ledger = {"the farm bill": _ledger(3, 0)["the farm bill"]}
    assert len(build.top_synchronized(ledger, DAY)) == 1
    ledger["the farm bill"]["daily"][DAY].update({"D": 9, "shown_D": 2})
    assert build.top_synchronized(ledger, DAY) == []
    assert build.top_synchronized_by_party(ledger, DAY)["D"] == []


def test_the_stock_wording_rule_reads_only_the_uses_that_cannot_be_a_name():
    engine = phrases.PhraseEngine()
    engine.build([_st(i, "Today we passed the farm bill with help.") for i in range(3)]
                 + [_st(100 + i, "Today we passed The Farm Bill with help.") for i in range(4)])
    assert engine.df[(119, "D")]["the farm bill"] == 3


def _row(ngram, party, offices, units, **more):
    return {"ngram": ngram, "slug": build.phrase_slug(ngram), "party": party, "day_peak": units, "offices": offices,
            "counts": {party: units}, "office_counts": {party: offices}, "listed_for": [party],
            "family_counts": {party: units}, "family_count": units, "velocity": 1.0, "series": [], **more}


def test_the_most_synchronized_phrase_is_the_one_most_offices_used():
    rows = [_row("lower costs for working families", "D", 9, 9), _row("protect rural health care", "D", 14, 8)]
    best = build.most_synchronized(rows, "D", DAY, "daily_line")
    assert (best["ngram"], best["offices"]) == ("protect rural health care", 14)
    assert build.most_synchronized([_row("protect rural health care", "D", 2, 3)], "D", DAY, "daily_line") is None


def test_a_phrase_filed_under_the_other_party_is_still_this_partys():
    """2026-09-11: the pooled table files a shared phrase under the larger caucus only."""
    shared = _row("protect rural health care", "D", 30, 30)
    shared["counts"]["R"] = shared["office_counts"]["R"] = shared["family_counts"]["R"] = 19
    best = build.most_synchronized([shared, _row("lower costs for working families", "R", 8, 8)], "R", DAY, "daily_line")
    assert (best["ngram"], best["party"], best["offices"]) == ("protect rural health care", "R", 19)


def test_the_line_never_says_nothing_else_was_shared():
    kept = "Today 26 of us released statements."
    for claim in ("Beyond that, across our 26 statements today, no other phrase or message was shared widely enough to report.",
                  "Across 63 statements today, no message rose to the level of a shared message among us.",
                  "Beyond that, we decline to introduce any topic.",
                  # the wordings the first list missed, one per published line that used it
                  "Beyond that, our 99 statements today do not converge on additional shared messages.",
                  "Across our 130 statements, this was the only line shared widely enough to register.",
                  "Beyond these two threads, we do not report additional shared messages for today.",
                  "Across 48 statements today, only one phrase reached shared usage among us, and it was narrow.",
                  "Across 83 statements, this is the one message that rises to the level of a shared focus today.",
                  "Across 59 statements, this is the extent of our shared message today.",
                  "Across 40 statements, we do not have a dominant message today.",
                  "Beyond that, there is nothing further to report."):
        assert distill.drop_absence_sentences(f"{kept} {claim}") == kept
    # cutting must not lose a finding, or leave a fragment: the fixed template is printed instead
    for loses in ("Across 52 statements, no phrase was shared by more than a few of us today, with one exception: the "
                  "phrase generations to come registered among 5 of us, first recorded in our corpus from Jodey C. "
                  "Arrington (R-TX).",
                  "The only measured coordination we can report is the phrase fought so hard, appearing 3 times.",
                  f"{kept} This is the one message 9 of us carried.",
                  # 2026-10-13, 09-14, 10-21, 10-29 and 10-06: "the closest to" says nothing else was shared
                  "The closest approach to a shared message is the phrase need to keep, recorded among 4 of us.",
                  "The closest to a common thread is the phrase of artificial intelligence, appearing 4 times.",
                  "The closest alignment is the phrase hundreds of thousands, recorded 4 times.",
                  "9 of us used the phrase need to keep, though it does not rise to a coordinated message on its own.",
                  # a sentence split at an initial must never publish half a name
                  f"{kept} It was first recorded in our corpus from Jodey C. Arrington (R-TX), with no other phrase "
                  "close to it.",
                  f"{kept} It was first recorded in our corpus from Gen. Smith (R-NJ), with no other phrase close.",
                  "The nearest thing to a shared message is the phrase need to keep, recorded among 4 of us.",
                  "The closest we come to a shared message is the phrase need to keep, recorded among 4 of us."):
        assert distill.drop_absence_sentences(loses) == ""
    for quoted in ('9 of us carried "no one is above the law".', "9 of us said the plan does not rise to the moment.",
                   '9 of us carried “no other country”.'):
        assert distill.drop_absence_sentences(quoted) == quoted
    stats = distill.build_stats("R", DAY, 26, [], None, phrases_listed=8)
    assert "No phrase was shared" not in distill._compose_dry(stats)
    assert "No phrase was shared" in distill._compose_dry(distill.build_stats("R", DAY, 26, [], None, phrases_listed=0))


def test_the_feed_counts_the_rows_the_page_lists():
    """The real day the review found: the feed said 17 and 3, and the page lists 10 and 10."""
    data = json.loads((config.DERIVED / "days" / "2026-12-23.json").read_text(encoding="utf-8"))
    feed = site.atom_feed([("2026-12-23", data)])
    feed = feed.decode("utf-8") if isinstance(feed, bytes) else feed
    listed = {p: site._party_column(p, site.party_rows(data, p), set(), 0, None).count('class="pcount"') for p in "DR"}
    assert f"Democrats {listed['D']}, Republicans {listed['R']}." in feed and listed == {"D": 10, "R": 10}


def test_a_two_office_claim_and_a_claim_without_links_say_so_on_the_page():
    data = json.loads((config.DERIVED / "days" / "2026-10-15.json").read_text(encoding="utf-8"))
    panel = site.daily_line_panel("D", data)
    assert "This claim comes from 2 offices." in panel
    tp = {"label": "x", "counts": {"offices": 3}, "citations": [{"url": "https://a.house.gov/1"}]}
    assert site.claim_shortfall(tp) is None
    assert site.claim_shortfall({"label": "x", "citations": []}) == public_strings.CLAIM_NO_LINKS_NOTE


def test_the_post_names_the_phrase_the_line_names():
    source = open(post_bluesky.__file__, encoding="utf-8").read()
    assert 'build.most_synchronized(' in source
