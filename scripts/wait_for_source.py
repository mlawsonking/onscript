"""RUN A's morning pass waits for the source's daily update before it reads.

WHY. From 2026-12-17 to 2027-01-01 the source first updated between 10:34 and 13:58 UTC (never on December 26), and the
morning collect started between 09:33 and 12:12 UTC, before the update on every one of those days. So each day
waited for the evening pass and was published about 21 hours after it ended. Any slip then broke 24 hours.

THE RULE. On a scheduled run, if the source has committed no release data since the last New York day ended,
and its update is near, look again every 5 minutes for up to 150 minutes. Then collect, whatever was found.

IT FAILS OPEN. Waiting is only a delay: not waiting is what the run did before. So an unreadable API, or any
crash here, ends the wait and the collect goes on. readiness.day_closed still decides what may publish.

THE BUDGETS MOVE TOGETHER: collect.yml's job timeout holds this wait and the collect;
wait_for_collect.BOUND_SECONDS holds both from the moment RUN B starts."""
from __future__ import annotations

import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

WAIT = timedelta(minutes=150)
POLL_SECONDS = 300
ERROR_BUDGET = 3
# The earliest update seen from 2026-12-17 to 2027-01-01 was 10:34 UTC. A run whose whole wait would end
# before this cannot meet the update, so it does not wait.
EARLIEST_UPDATE_UTC = (10, 30)
# The latest was 13:58. Past this hour the update is missing, not near: the source skipped 2026-12-26 altogether.
LATEST_UPDATE_UTC = (16, 0)


def decide(now: datetime, started: datetime, day_end: datetime, updated: datetime | None, errors: int = 0) -> tuple[str, str]:
    """("collect" or "wait", why). Pure: every instant arrives as an argument, in UTC."""
    if updated is not None and updated >= day_end:
        return "collect", f"the source updated at {updated:%Y-%m-%d %H:%M}Z, after the day ended"
    if errors >= ERROR_BUDGET:
        return "collect", f"the source's update time could not be read {errors} times in a row"
    earliest, latest = (day_end.replace(hour=h, minute=m, second=0, microsecond=0)
                        for h, m in (EARLIEST_UPDATE_UTC, LATEST_UPDATE_UTC))
    if now >= latest:
        return "collect", "the hours when the source updates have passed without an update"
    if started + WAIT < earliest:
        return "collect", "the source's update is further away than this run may wait"
    if now - started >= WAIT:
        return "collect", f"no update after {int(WAIT.total_seconds() // 60)} minutes"
    return "wait", "the source has not updated since the day ended"


def main(*, read=None, clock=None, sleep=time.sleep) -> int:
    from pipeline import fetch, readiness, util
    read = read or fetch.data_pushed_at
    clock = clock or (lambda: datetime.now(timezone.utc))
    started, errors = clock(), 0
    while True:
        now = clock()
        # The day is the one that had ended when the run began, so a wait cannot move on to the next day.
        day_end = readiness.day_end_utc(util.product_day(started))
        updated = readiness._utc(read())
        errors = 0 if updated else errors + 1
        action, why = decide(now, started, day_end, updated, errors)
        print(f"[source] {now:%H:%M}Z {action}: {why}", flush=True)
        if action == "collect":
            return 0
        sleep(POLL_SECONDS)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as e:  # noqa: BLE001 - see IT FAILS OPEN
        print(f"::warning::the wait for the source stopped early ({e!r}); collecting now", flush=True)
