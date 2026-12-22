"""The Daily Line's opening count is a count of press releases, and says so.

Until 2026-12-22 the deterministic template opened "Today {n} of us released statements", where n is
the day's publication count. On 2026-12-18 the Republican line said 96 of us; 96 releases came from 58
offices. Day records and posted threads are published history and are not rewritten, so the pages that
show them restate or label the unit. Built on the committed days (docs/37 rule 2).
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

from pipeline import distill, post_bluesky, public_strings, site, verify

ROOT = Path(__file__).resolve().parent.parent
DAYS = ROOT / "data" / "derived" / "days"
FALSE_FORM = re.compile(r"\d+ of us (?:have )?released")


def _day(day: str) -> dict:
    return json.loads((DAYS / f"{day}.json").read_text(encoding="utf-8"))


def _lines():
    for path in sorted(DAYS.glob("2*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        for party in ("D", "R"):
            line = (record.get("daily_lines") or {}).get(party)
            if isinstance(line, dict) and isinstance(line.get("stats"), dict):
                yield record["day"], party, line


def _as_first_published(day: str, party: str) -> dict:
    """The committed day with that party's line opening the way the old template opened it."""
    record = _day(day)
    line = record["daily_lines"][party]
    n = line["stats"]["statements"]
    text = re.sub(r"^(?:Today \d+ of us released statements|We released \d+ statements today)\.",
                  f"Today {n} of us released statements.", line["composite"])
    assert text.startswith(f"Today {n} of us released statements.")
    line["composite"] = text
    if isinstance(line.get("structured_output"), dict):
        line["structured_output"]["composite"] = text
    return record


def test_every_committed_party_day_composes_with_the_count_in_its_own_unit():
    seen = {"D": 0, "R": 0}
    for day, party, line in _lines():
        n = line["stats"]["statements"]
        for text in (distill._compose_dry(line["stats"]), distill._quiet_dry(line["stats"])):
            assert not FALSE_FORM.search(text), (day, party, text)
            assert text.startswith(f"We released {n} statement{'' if n == 1 else 's'} today."), (day, party)
        seen[party] += 1
    assert min(seen.values()) >= 150 and seen["D"] == seen["R"], seen


def test_the_verifier_refuses_the_release_count_stated_as_members():
    for day, party in (("2026-12-18", "R"), ("2026-12-17", "D"), ("2026-07-27", "D")):
        stats = _day(day)["daily_lines"][party]["stats"]
        blob = json.dumps(stats, ensure_ascii=False)
        true_line = distill._compose_dry(stats)
        assert verify.verify_daily_line({"composite": true_line}, blob, stats=stats) == (True, [])
        false_line = true_line.replace(distill.publication_count_sentence(stats["statements"]),
                                       f"Today {stats['statements']} of us released statements.")
        assert false_line != true_line
        ok, reasons = verify.verify_daily_line({"composite": false_line}, blob, stats=stats)
        assert not ok and verify.daily_line_reason_categories(reasons) == ["member-count"], (day, reasons)
        assert "member-count" in site.REJECTION_CATEGORY_TEXT
    # A release count that happens to equal a supported member count is still refused.
    ok, _ = verify.member_counts_supported("3 of us released statements.", {"statements": 3, "sync_min": 3})
    assert not ok


def test_the_unit_check_refuses_no_line_the_model_ever_published():
    checked = 0
    for day, party, line in _lines():
        if line.get("generator") in site.PRODUCTION_GENERATORS:
            assert verify.member_counts_supported(line["composite"], line["stats"]) == (True, []), (day, party)
            checked += 1
    assert checked >= 100, checked


def test_a_stored_line_is_restated_on_its_page_and_the_page_says_so():
    record = _as_first_published("2026-12-18", "R")
    before = copy.deepcopy(record)
    n = record["daily_lines"]["R"]["stats"]["statements"]
    panel = site.daily_line_panel("R", record)
    assert f"We released {n} statements today." in panel and not FALSE_FORM.search(panel)
    assert site.esc(public_strings.COUNT_UNIT_CORRECTION_NOTE) in panel
    assert "<code>corrected</code>" in panel
    assert record == before                                   # the published record is not touched
    # A line the old template did not write is shown as stored, with no note.
    other = site.daily_line_panel("D", _day("2026-12-15"))
    assert site.esc(public_strings.COUNT_UNIT_CORRECTION_NOTE) not in other
    # Only the line's own recorded count is restated: an unexplained number is left for a person.
    assert distill.restate_legacy_count("Today 12 of us released statements. x", {"statements": 9})[1] is False


def test_threads_say_statements_and_the_archive_labels_the_old_ones_as_posted():
    for party in ("D", "R"):
        for day, p, line in _lines():
            if p == party and distill.restate_legacy_count(line["composite"], line["stats"])[1]:
                record = _day(day)
                fresh = distill._compose_dry(line["stats"])
                record["daily_lines"][party]["composite"] = fresh
                (record["daily_lines"][party].get("structured_output") or {}).update(composite=fresh)
                for post_date in (day, "2027-01-01"):          # on the day, and posted late
                    thread = " ".join(post_bluesky.build_thread(day, party, record, post_date=post_date))
                    assert not FALSE_FORM.search(thread), (day, party)
                    assert re.search(r"We released \d+ statements? (?:today|on " + day + r")\.", thread)
                break
        else:
            raise AssertionError(party)
    posted = {"day": "2026-12-18", "party": "R", "status": "authenticated", "root_uri": "at://d/app.bsky.feed.post/k",
              "thread": ["On 2026-12-18 96 of us released statements."]}
    page = site.posts_log_body([posted, {**posted, "thread": ["We released 96 statements today."]}])
    assert "On 2026-12-18 96 of us released statements." in page        # shown as posted
    assert page.count(site.esc(public_strings.POSTED_COUNT_UNIT_NOTE)) == 1
