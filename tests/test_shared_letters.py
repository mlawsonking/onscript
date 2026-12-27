"""Several offices' copies of one letter are one source, and the site says when a count can still grow.

Finding 6: offices reissue one letter behind their own introductions, and each copy counted as an independent
source. Finding 7: the home page said a day's releases are complete the next
morning. Both rulings are Michael's, 2026-12-27.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from pipeline import build, config, document_families as families, instrument_fingerprint, phrases, public_strings, site, verify

LETTER = " ".join(f"letter{i}" for i in range(100))


def _st(sid, text, party="D", day="2026-08-18", office=None, group=None):
    return {"id": sid, "text": text, "title": sid, "published_at": day, "lane": 1, "syndicated": False,
            "member": {"bioguide": office or f"M{sid}", "party": party}, "joint_group": group}


def _own(name, n):
    return " ".join(f"{name}{i}" for i in range(n))


def _units(rows):
    return {row["id"]: phrases._unit_key(row) for row in rows}


def _reissued(party="D"):
    """Six offices, one letter, introductions of different lengths."""
    return [_st(f"{party}{k}", f"{_own(f'intro{k}x', 12 * k)} {LETTER}", party) for k in range(6)]


def test_one_letter_behind_six_introductions_is_one_source_and_six_offices():
    rows = _reissued()
    five = [families.shingles(row["text"]) for row in rows]
    assert families.exact_similarity(five[1], five[5]) < config.DOCUMENT_FAMILY_JACCARD     # the old rule's miss
    families.apply_families(rows)
    assert len(set(_units(rows).values())) == 1
    claim = {"label": "letter3 letter4 letter5", "statements": [row["id"] for row in rows]}
    by_id = {row["id"]: row for row in rows}
    assert len(verify.key_carrying_units(claim, by_id)) == 1
    assert len(verify.key_carrying_offices(claim, by_id)) == 6


def test_the_cutoff_is_the_share_of_the_shorter_release():
    # 107 words have 100 eight-word runs; sharing the first k + 7 words shares exactly k of them.
    def pair(k):
        words = _own("s", 107).split()
        return [_st("long", " ".join(words) + " " + _own("tail", 80)),
                _st("short", " ".join(words[:k + 7]) + " " + _own("z", 100 - k))]
    for k, joined in ((60, True), (59, False)):
        rows = pair(k)
        assert len(families.shingles(rows[1]["text"], 8)) == 100
        assert bool(families.shared_letters(rows)) is joined, k
    assert config.SHARED_LETTER_SHARE_MIN == 0.60 and config.SHARED_LETTER_SHINGLE_K == 8


def test_one_office_or_two_days_do_not_make_a_shared_letter():
    assert families.shared_letters([_st("a", LETTER, office="M1"), _st("b", LETTER + " end", office="M1")]) == []
    assert families.shared_letters([_st("a", LETTER), _st("b", LETTER + " end", day="2026-08-19")]) == []


def test_a_chain_of_overlaps_is_not_one_letter():
    # b shares over 60% with a, and c with b, but c shares under 60% with a.
    words = _own("w", 300).split()
    rows = [_st("a", " ".join(words[:140])), _st("b", " ".join(words[45:180])), _st("c", " ".join(words[90:220]))]
    families.apply_families(rows)
    units = _units(rows)
    assert units["a"] == units["b"] != units["c"]


def test_a_letter_takes_in_the_whole_family_it_touches_and_a_second_pass_changes_nothing():
    rows = [_st("a", _own("intro", 60) + " " + LETTER), _st("b", LETTER, group="joint:x"),
            _st("c", _own("other", 90), day="2026-08-17", group="joint:x"), _st("d", _own("alone", 90))]
    assert families._apply_shared_letters(rows) == 1
    assert [row["joint_group"] for row in rows] == ["joint:x", "joint:x", "joint:x", None]
    assert families._apply_shared_letters(rows) == 0
    families.annotate_all_families(rows)
    family = rows[0]["document_family"]
    assert family["duplicate_class"] == "shared_letter" and family["publication_count"] == 3
    assert family["versions"]["share_of_shorter"] == config.SHARED_LETTER_SHARE_MIN


def test_the_rule_is_the_same_for_both_parties():
    sizes = []
    for party in ("D", "R"):
        rows = _reissued(party)
        families.apply_families(rows)
        sizes.append(len(set(_units(rows).values())))
    assert sizes == [1, 1]


def test_the_cutoff_is_published_and_fingerprinted():
    page = site.methodology_body()
    assert ("at least 60% of the 8-word runs in the shorter one also appear in the longer one") in page
    assert {"SHARED_LETTER_SHARE_MIN", "SHARED_LETTER_SHINGLE_K"} <= set(instrument_fingerprint.LIVE_THRESHOLD_NAMES)


def test_the_home_page_no_longer_says_a_day_is_complete_the_next_morning():
    banner = site.temporal_state_banner("today", "2026-12-24")
    assert "2026-12-24" in banner and public_strings.LATE_POSTING_NOTE in banner
    body = site.day_view_body("2026-12-24", site._load_json(site.DERIVED / "days" / "2026-12-24.json"), set(), 0,
                              is_today=True)
    assert public_strings.LATE_POSTING_NOTE in body
    assert "complete the next morning" not in banner + body


def test_a_page_whose_phrase_stops_qualifying_keeps_its_numbers_and_says_so():
    """A real published page, a ledger without its phrase, then the phrase back again."""
    source = next(p for p in sorted((site.DERIVED / "phrases").glob("*.json"))
                  if p.stem != "top" and site.public_phrase_window(site._load_json(p))["series"])
    page = site._load_json(source)
    page.pop("no_longer_tracked", None)
    entry = {"ngram": page["ngram"], "n": page["n"], "first_seen": page["first_seen"], "df_weight": 1.0,
             "peak_units": 3, "boilerplate": False, "daily": {"2026-08-18": {"D": 3}}}
    saved = site.DERIVED
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        (out / "phrases").mkdir()
        target = out / "phrases" / source.name
        target.write_text(json.dumps(page), encoding="utf-8")
        try:
            site.DERIVED = out
            build.build_derived([], {}, {}, out, focus_day="2026-08-18")
            marked = site._load_json(target)
            assert marked == {**page, "no_longer_tracked": True}
            assert public_strings.NO_LONGER_TRACKED_NOTE in site.phrase_page_body(marked)
            assert site.phrase_search_index() == []
            build.build_derived([], {page["ngram"]: entry}, {}, out, focus_day="2026-08-18")
            back = site._load_json(target)
            assert "no_longer_tracked" not in back
            assert public_strings.NO_LONGER_TRACKED_NOTE not in site.phrase_page_body(back)
        finally:
            site.DERIVED = saved


def test_three_day_records_withhold_the_address_of_a_release_that_names_a_private_person():
    for day in ("2026-07-16", "2026-07-21", "2026-09-15"):
        record = json.loads((site.DERIVED / "days" / f"{day}.json").read_text(encoding="utf-8"))
        withheld = [c for duet in record["duets"] for side in duet["sides"].values() for c in side
                    if c.get("link_withheld")]
        assert len(withheld) == 1 and withheld[0]["url"] == "", day
