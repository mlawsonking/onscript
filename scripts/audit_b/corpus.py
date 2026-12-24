"""Audit B corpus reader: an independent reader of the monthly press-release files.

Written for the 2026-12-22 production audit (job B). It deliberately imports nothing from
pipeline/ or scripts/: the point of audit B is to recompute essay figures with code that
shares no logic with the code that produced them. Standard library only.

Monthly files: <data root>/raw/congress-press/YYYY-MM.jsonl, one JSON record per line.
The data root comes from ONSCRIPT_DATA_ROOT (default H:/onscript-data).

Snapshot reconstruction. The essays were measured on the mirror as it stood in July 2026.
The mirror on disk was re-downloaded on 2026-12-22 and has grown since. Every record carries
collected_at, so `snapshot` keeps only records collected on or before a cutoff. That
recovers the July record set as closely as the files allow; it cannot undo later edits to a
record's text (updated_at), and records that upstream removed after July are simply absent.
"""
from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path

DATA_ROOT = Path(os.environ.get("ONSCRIPT_DATA_ROOT") or "H:/onscript-data")
MIRROR = DATA_ROOT / "raw" / "congress-press"

# Cutoff for the July snapshot. Measured in audit B by snapshot_probe.py: keeping records
# collected on or before 2026-07-10 reproduces the provenance-seam essay's three lane totals
# for files 2001-01..2026-07 exactly (legacy 485,948, scraper 200,033, page_html 2,839), plus
# 19 records with no date_source that the essay's lane list does not name. 2026-07-09 is short
# by 141 and 2026-07-11 is over by 116, so the day is pinned.
JULY_SNAPSHOT_CUTOFF = "2026-07-10T23:59:59"
WORD_RE = re.compile(r"[a-z']+")


def month_files(first: str = "2001-01", last: str = "2026-12"):
    if not MIRROR.is_dir():
        raise SystemExit(f"monthly files not found under {MIRROR}; set ONSCRIPT_DATA_ROOT")
    for p in sorted(MIRROR.glob("*.jsonl")):
        if first <= p.stem <= last:
            yield p


def records(first: str = "2001-01", last: str = "2026-12", cutoff: str | None = None):
    """Yield raw records (dicts) from monthly files first..last.

    cutoff: keep only records whose collected_at is <= cutoff (ISO string compare). Records
    with no collected_at are kept (none exist in the 2026-12-22 mirror).
    """
    for p in month_files(first, last):
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                r = json.loads(line)
                if cutoff is not None:
                    ca = r.get("collected_at")
                    if ca and ca[:19] > cutoff:
                        continue
                yield r


def party_letter(r) -> str | None:
    p = ((r.get("member") or {}).get("party") or "").strip().lower()
    if p.startswith("dem"):
        return "D"
    if p.startswith("rep"):
        return "R"
    if p:
        return "I"
    return None


def bioguide(r) -> str | None:
    return (r.get("member") or {}).get("bioguide_id") or None


def chamber(r) -> str | None:
    return (r.get("member") or {}).get("chamber") or None


def lane(r) -> str:
    return r.get("date_source") or "unknown"


def text_lower(r) -> str:
    return (r.get("text") or "").lower()


def words(r) -> list[str]:
    return WORD_RE.findall(text_lower(r))


def weekday(d: str) -> int:
    """0 = Monday .. 6 = Sunday, from a YYYY-MM-DD string."""
    return date(int(d[:4]), int(d[5:7]), int(d[8:10])).weekday()
