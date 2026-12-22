"""Mirror only the month files one Congress needs (the per-Congress cut of download_alexandria.py).

The full 2001-to-now mirror is about 2.5 GB and takes most of an hour. A job that builds one
Congress's shards reads 25 month files at most, so it fetches those and nothing else.

  python scripts/search/fetch_congress_mirror.py 116

Exit 1 when a month the build would read cannot be fetched after three tries, unless it is one
of the four months upstream has never published or it has not happened yet. `fetch_month` returns
None for a missing file and for a failed request alike, and a shard built on a silently short
mirror would be wrong without saying so.
"""
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
try:
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from pipeline import alexandria, fetch, util  # noqa: E402

# Months upstream has never published: the full mirror taken on bobbo on 2026-12-22 (308 files,
# 716,545 records, zero failed requests) got a 404 for exactly these.
KNOWN_ABSENT = frozenset({"2002-09", "2002-10", "2002-11", "2005-08"})
ATTEMPTS = 3


def main() -> int:
    congress = int(sys.argv[1])
    start, end = alexandria.congress_range(congress)
    months = list(util.daterange_months(start, end))
    present, absent, records = 0, [], 0
    for year, month in months:
        fetched = None
        for attempt in range(ATTEMPTS):
            fetched = fetch.fetch_month(year, month)
            if fetched is not None:
                break
            time.sleep(2 * (attempt + 1))
        if fetched is None:
            absent.append(f"{year}-{month:02d}")
            continue
        present += 1
        records += len(fetched)
    print(f"[mirror] congress {congress}: {present} of {len(months)} months present, "
          f"{records:,} records, absent after {ATTEMPTS} tries: {absent or 'none'}", flush=True)
    this_month = date.today().strftime("%Y-%m")
    unexplained = [month for month in absent if month not in KNOWN_ABSENT and month <= this_month]
    if unexplained or not present:
        print(f"[mirror] REFUSING to build: months that should exist could not be fetched: "
              f"{unexplained or 'all of them'}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
