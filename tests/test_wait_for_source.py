"""RUN A's morning pass waits for the source's daily update (scripts/wait_for_source.py)."""
from __future__ import annotations

import importlib.util
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pipeline import fetch, readiness, util

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("wait_for_source", ROOT / "scripts" / "wait_for_source.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
_spec = importlib.util.spec_from_file_location("wait_for_collect", ROOT / "scripts" / "wait_for_collect.py")
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)

# Production's own instants, UTC: when the morning collect was created, when the next one (or the evening pass)
# was, and the first data commit of that day. Read from the two repositories on 2027-01-01.
MORNINGS = """2026-12-17 10:21 11:30|2026-12-18 09:57 11:02|2026-12-19 09:33 10:34|2026-12-20 09:40 10:39
2026-12-21 11:03 12:38|2026-12-22 10:39 12:30|2026-12-23 10:42 12:06|2026-12-24 10:49 12:09|2026-12-25 10:58 12:01
2026-12-27 10:38 11:38|2026-12-28 12:12 13:58|2026-12-29 11:29 13:21|2026-12-30 11:08 12:36
2026-12-31 11:27 12:57|2027-01-01 11:41 13:28""".replace("\n", "|").split("|")


def _t(day: str, clock: str) -> datetime:
    return datetime.fromisoformat(f"{day}T{clock}:00+00:00")


def _run(start: datetime, commits: list[datetime], *, broken: bool = False) -> tuple[datetime, int]:
    """Drive main() on a fake clock. Returns when it let the collect go, and how often it looked."""
    now, looks = [start], [0]

    def read():
        looks[0] += 1
        seen = [c for c in commits if c <= now[0]]
        return None if broken or not seen else max(seen).isoformat().replace("+00:00", "Z")

    def sleep(seconds):
        now[0] += timedelta(seconds=seconds)

    assert S.main(read=read, clock=lambda: now[0], sleep=sleep) == 0
    return now[0], looks[0]


def test_every_real_morning_would_have_met_its_update():
    for row in MORNINGS:
        day, start, update = row.split()
        begun, came = _t(day, start), _t(day, update)
        assert begun < came, "on each of these mornings the collect started first"
        went, _ = _run(begun, [came - timedelta(days=1), came])
        assert came <= went <= came + timedelta(seconds=S.POLL_SECONDS), row


def test_a_day_the_source_skipped_waits_once_and_then_collects():
    before = [_t("2026-12-25", "12:01")]
    went, _ = _run(_t("2026-12-26", "10:30"), before)
    assert went == _t("2026-12-26", "13:00")
    went, looks = _run(_t("2026-12-26", "22:57"), before)
    assert went == _t("2026-12-26", "22:57") and looks == 1, "the evening pass does not wait again"


def test_the_usual_evening_pass_does_not_wait():
    went, looks = _run(_t("2027-01-01", "00:53"), [_t("2026-12-31", "12:57")])
    assert went == _t("2027-01-01", "00:53") and looks == 1


def test_a_run_just_after_midnight_does_not_wait_for_an_update_hours_away():
    went, looks = _run(_t("2027-01-01", "06:00"), [_t("2026-12-31", "12:57")])
    assert went == _t("2027-01-01", "06:00") and looks == 1


def test_an_unreadable_source_ends_the_wait():
    went, looks = _run(_t("2026-12-30", "11:08"), [], broken=True)
    assert looks == S.ERROR_BUDGET and went < _t("2026-12-30", "11:20")


def test_a_code_push_after_midnight_does_not_close_a_day():
    """The maintainer pushed code twice on 2026-12-23 evening. Had it been after midnight, the day was 'closed'."""
    manifest = {"generated_at": "2026-12-24T07:00:00Z",
                "source_freshness": {"ok": True, "pushed_at": "2026-12-24T06:00:00Z",
                                     "data_pushed_at": "2026-12-23T12:06:14Z"}}
    assert readiness.day_closed("2026-12-23", manifest) is False
    manifest["source_freshness"]["data_pushed_at"] = "2026-12-24T06:30:00Z"
    assert readiness.day_closed("2026-12-23", manifest) is True
    manifest["source_freshness"]["data_pushed_at"] = None
    assert readiness.day_closed("2026-12-23", manifest) is True, "a failed lookup falls back to pushed_at"


def test_freshness_reads_the_data_folder_and_survives_a_failed_lookup():
    real = util.http_get

    def answer(url, timeout=30):
        if "commits?path=data" in url:
            return json.dumps([{"commit": {"committer": {"date": "2026-12-23T12:06:14Z"}}}]).encode()
        return json.dumps({"pushed_at": "2026-12-23T21:18:32Z"}).encode()

    def half(url, timeout=30):
        if "commits" in url:
            raise OSError("down")
        return answer(url)

    try:
        util.http_get = answer
        got = fetch.upstream_freshness()
        assert (got["pushed_at"], got["data_pushed_at"]) == ("2026-12-23T21:18:32Z", "2026-12-23T12:06:14Z")
        util.http_get = half
        got = fetch.upstream_freshness()
        assert got["ok"] is True and got["data_pushed_at"] is None
    finally:
        util.http_get = real


def test_the_workflow_waits_only_on_schedule_and_then_reads_main():
    text = (ROOT / ".github" / "workflows" / "collect.yml").read_text(encoding="utf-8")
    at = text.index("python scripts/wait_for_source.py")
    assert "if: github.event_name == 'schedule'" in text[at - 200:at]
    again = text.index("ref: main", at)
    assert at < again < text.index("release_state.py fetch")
    assert "if: github.event_name == 'schedule'" in text[again - 120:again], "a run by hand keeps its branch"


def test_the_budgets_hold_the_wait():
    text = (ROOT / ".github" / "workflows" / "collect.yml").read_text(encoding="utf-8")
    job = int(re.search(r"(?m)^    timeout-minutes: (\d+)$", text).group(1))
    wait, slowest, smallest_gap = S.WAIT.total_seconds() / 60, 132, 78
    assert job >= wait + slowest
    assert C.BOUND_SECONDS / 60 >= wait + slowest - smallest_gap, "RUN B must outwait RUN A's wait and its work"
