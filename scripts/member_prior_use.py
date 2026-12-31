"""Which page phrases were already in releases dated before the daily archive starts?

A member page may call a use the earliest we hold only when no older release has the phrase. The older months
(2001 on) are too large for the daily run, so this writes what that run needs: for every phrase with a public
page, the earliest older date and the number of older releases with it. No release text, address or name of a
member is written.

    python scripts/member_prior_use.py --raw <folder of YYYY-MM.jsonl months>

REFRESH. Run it again where the older months are, and commit the file, when new phrase pages should be able to
show a first use. A phrase that is not in the file is never shown as a first use, so a stale file hides rows
and cannot make a false one.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import build, config, member_pages, util  # noqa: E402

_READER = None


def _start(phrases: list[str]) -> None:
    global _READER
    _READER = member_pages.HyphenBlind(phrases)


def scan_month(path: str) -> tuple[dict, dict, Counter]:
    """({phrase: earliest date}, {phrase: releases}, Counter of releases by year) before the archive."""
    first, count, years = {}, Counter(), Counter()
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            day = (row.get("date") or "")[:10]
            if not day:
                years["undated"] += 1
                continue
            if day >= member_pages.ARCHIVE_START:
                continue
            years[day[:4]] += 1
            for phrase in _READER.carried(row):
                count[phrase] += 1
                first[phrase] = min(day, first.get(phrase, day))
    return first, count, years


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", required=True)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    phrases = sorted({member_pages._fold(p) for p in build.existing_phrase_pages(config.DERIVED / "phrases").values()})
    months = sorted(str(p) for p in Path(args.raw).glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].jsonl"))
    first, count, years = {}, Counter(), Counter()
    with ProcessPoolExecutor(args.workers, initializer=_start, initargs=(phrases,)) as pool:
        for month_first, month_count, month_years in pool.map(scan_month, months):
            count.update(month_count)
            years.update(month_years)
            for phrase, day in month_first.items():
                first[phrase] = min(day, first.get(phrase, day))
    undated = years.pop("undated", 0)
    util.write_json(member_pages.PRIOR_USE_FILE, {
        "schema_version": 1, "before": member_pages.ARCHIVE_START, "releases": sum(years.values()), "undated": undated,
        "by_year": dict(sorted(years.items())),
        "phrases": {p: [first[p], count[p]] if p in first else [] for p in phrases}}, indent=None)
    print(f"{len(phrases):,} phrases, {len(first):,} used before {member_pages.ARCHIVE_START}, in {sum(years.values()):,} releases")


if __name__ == "__main__":
    main()
