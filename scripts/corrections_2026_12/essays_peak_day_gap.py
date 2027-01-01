"""Which counted offices the project's phrase tokenizer misses on the 2013-07-17 peak day, and why.

Prints, for each release holding "the employer mandate" as a run of words that the tokenizer does not
count, the few words around it. Read-only; writes nothing.

Run: C:/ProgramData/miniconda3/python.exe scripts/corrections_2026_12/essays_peak_day_gap.py --data H:/onscript-data
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import essays_peak_day as peak_day  # noqa: E402
from pipeline import phrases  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--data", type=Path, required=True)
PHRASE, PARTY, DAY, _ = peak_day.RECEIPTS[0]
seen: dict[str, bool] = {}
gaps = []
for r in peak_day.load(ap.parse_args().data, DAY):
    m = r.get("member") or {}
    if (r.get("date") or "")[:10] != DAY or (m.get("party") or "")[:1] != PARTY or not peak_day.has(r["text"], PHRASE):
        continue
    counted = (PHRASE, 3) in phrases._doc_ngrams(r["text"], r, hold_person_spans=False)
    seen[m["name"]] = seen.get(m["name"], False) or counted
    if not counted:
        gaps.append((m["name"], r["url"], [r["text"][max(0, x.start() - 60):x.end() + 40]
                                           for x in re.finditer(r"the\W+employer\W+mandate", r["text"], re.I)]))
print("offices", len(seen), "counted by the tokenizer", sum(seen.values()))
for row in gaps:
    print("office missed" if not seen[row[0]] else "office counted by another release", ascii(row))
