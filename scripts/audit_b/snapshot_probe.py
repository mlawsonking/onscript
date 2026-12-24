"""Audit B: find the collected_at cutoff that reproduces the July 2026 mirror.

The provenance-seam essay states the mirror as 303 monthly files (2001-01..2026-07) with lane
totals legacy 485,948, scraper 200,033, page_html 2,839 (688,820 records). This probe prints,
for files 2001-01..2026-07, the lane totals of every record collected up to each candidate
cutoff day, so the snapshot cutoff in corpus.py is a measured choice, not a guess.

Run: C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/snapshot_probe.py
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus  # noqa: E402

TARGET = {"legacy": 485948, "scraper": 200033, "page_html": 2839}


def main() -> None:
    base = Counter()
    late = Counter()  # (collected day, lane) for records collected after 2026-06-30
    files = 0
    for p in corpus.month_files("2001-01", "2026-07"):
        files += 1
    for r in corpus.records("2001-01", "2026-07"):
        ca = (r.get("collected_at") or "")[:10]
        if ca and ca > "2026-06-30":
            late[(ca, corpus.lane(r))] += 1
        else:
            base[corpus.lane(r)] += 1
    print(f"files 2001-01..2026-07 on disk: {files}")
    print(f"target lane totals (essay): {TARGET} total {sum(TARGET.values())}")
    days = sorted({d for d, _ in late})
    run = Counter(base)
    print(f"collected <= 2026-06-30: {dict(run)} total {sum(run.values())}")
    for d in days:
        for (dd, ln), n in late.items():
            if dd == d:
                run[ln] += n
        diff = {k: run.get(k, 0) - v for k, v in TARGET.items()}
        print(f"collected <= {d}: {dict(run)} total {sum(run.values())} diff vs essay {diff}")


if __name__ == "__main__":
    main()
