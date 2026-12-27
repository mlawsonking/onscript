"""Does congress-legislators list the whole of the next Congress yet? Read-only (docs/07 P13).

At a Congress boundary the committed roster stops speaking and pages print bare counts until it is
refreshed. A refresh taken while upstream has listed only part of the new House still prints the right
horizon, so the horizon proves nothing. This counts seats on the day after the committed horizon, with
the bounds the suite holds every committed day to, and says READY or NOT YET. It changes no file.

    C:\\ProgramData\\miniconda3\\python.exe scripts\\roster_upstream_ready.py

Exit 0 ready, 3 not yet, 1 could not tell."""
from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline import denominators  # noqa: E402

# The bounds of tests/test_s74_13_roster_refresh.py: voting seats, allowing for vacancies.
HOUSE, SENATE = (425, 435), (96, 100)
READY, FAILED, NOT_YET = 0, 1, 3


def builder():
    spec = importlib.util.spec_from_file_location(
        "build_date_effective_roster", ROOT / "scripts" / "build_date_effective_roster.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


def seats(table: dict, day: str) -> Counter:
    out: Counter = Counter()
    for row in table["offices"].values():
        interval = denominators.active_interval(row, day)
        if interval and interval.get("voting_status", "voting") == "voting":
            out[interval.get("chamber")] += 1
    return out


def judge(table: dict, day: str) -> tuple[bool, str]:
    n = seats(table, day)
    ok = HOUSE[0] <= n["House"] <= HOUSE[1] and SENATE[0] <= n["Senate"] <= SENATE[1]
    return ok, (f"{'READY' if ok else 'NOT YET'}: on {day} upstream seats {n['House']} voting House members "
                f"(needs {HOUSE[0]} to {HOUSE[1]}) and {n['Senate']} senators (needs {SENATE[0]} to {SENATE[1]})")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--day", help="YYYY-MM-DD to judge; default the day after the committed horizon")
    args = parser.parse_args(argv)
    b = builder()
    try:
        day = args.day or (date.fromisoformat(denominators.roster_horizon()) + timedelta(days=1)).isoformat()
        head = subprocess.run(["git", "ls-remote", b.SOURCE_URL, "HEAD"], capture_output=True, text=True,
                              timeout=60, check=True).stdout.split()[0]
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        table = b.build({n: b._fetch(head, n) for n in b.FILES}, revision=head, retrieved_at=now,
                        valid_through=None, split_affiliations=True)
    except Exception as e:  # noqa: BLE001 - any failure here means "could not tell", never "not yet"
        print(f"COULD NOT TELL: {type(e).__name__}: {e}")
        return FAILED
    ok, line = judge(table, day)
    print(line)
    if ok:
        print("Run on or after that day, then the suite, the diff and the corrections check (docs/07 P13):\n"
              f"  scripts/build_date_effective_roster.py --revision {head} --retrieved-at <UTC time when you run it> "
              "--split-party-affiliations --out data/reference/date-effective-roster.json")
    return READY if ok else NOT_YET


if __name__ == "__main__":
    sys.exit(main())
