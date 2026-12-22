"""Audit B: recompute what can be recomputed of content/essays/self-audit.json (S1.9).

Independent of pipeline/ and scripts/. The headline statistic (mean pairwise weekly content
five-gram Jaccard overlap per party with member counts matched per week and capped at 40) is
not recomputed: the matched-member draw, the content-five-gram filter and the co-signed rule
are defined only in the original code, and the S1.9 shards were lost on 2026-11-30.
run_all.py marks those figures.

What this script recomputes from the monthly files: the four phrase receipts and the bars of
the race frame (race-2026-w23.svg, week 2022-W23, offices per party). For each phrase,
the ISO week of Congress 117 (2021-01-03..2023-01-02) with the most distinct Democratic offices
using it, and that count.
  primary  scraped lane (scraper + page_html, one lane until 2026-07-27), verbatim co-signed releases excluded: a record is co-signed when its
           normalized text appears under two or more distinct bioguide ids
  ALT      the same with co-signed releases kept
Snapshot: records collected by 2026-07-10 (the self-audit was rebuilt in July and August;
C117 records were all collected by then).

Run: C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/essay_self_audit.py [--json OUT]
About 1 minute.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus  # noqa: E402
from phrase_days import PhraseIndex, iso_week, norm_tokens  # noqa: E402

PHRASES = ["18 to 21 years old", "gun trafficking and straw purchases",
           "paid family and medical leave", "the price of prescription drugs"]
# Bars of figure race-2026-w23.svg (week 2022-W23), as labelled in the figure.
RACE = ["18 to 21 years old", "down on gun trafficking and", "out of the hands of",
        "to be signed into law", "as a member of the", "the united states house of",
        "national defense authorization act ndaa", "state of the union address"]
OUT: dict[str, object] = {}


def put(key, value, note=""):
    OUT[key] = {"value": value, "note": note}
    print(f"{key}\t{value}\t{note}")


def main(argv):
    idx = PhraseIndex(sorted(set(PHRASES + RACE)))
    owners = defaultdict(set)
    for r in corpus.records("2021-01", "2023-01", cutoff=corpus.JULY_SNAPSHOT_CUTOFF):
        d = (r.get("date") or "")[:10]
        if not ("2021-01-03" <= d <= "2023-01-02") or corpus.lane(r) not in ("scraper", "page_html"):
            continue
        bg, p = corpus.bioguide(r), corpus.party_letter(r)
        if not bg or p not in ("D", "R"):
            continue
        t = r.get("text") or ""
        owners[norm_tokens(t)].add(bg)
        idx.add(d, p, bg, t)
    cosigned = lambda d, p, bg, nt: len(owners[nt]) >= 2  # noqa: E731
    for ph in PHRASES:
        k = ph.replace(" ", "_")
        for label, ex in (("", cosigned), ("ALT_keep_cosigned.", None)):
            wk = idx.offices_by(ph, iso_week, party="D", exclude=ex)
            if not wk:
                put(f"{label}{k}.max_week_offices", 0)
                continue
            w = max(wk, key=wk.get)
            put(f"{label}{k}.max_week_offices", wk[w], w)
            put(f"{label}{k}.max_week", w)

    for ph in RACE:
        k = ph.replace(" ", "_")
        for P in "DR":
            wk = idx.offices_by(ph, iso_week, party=P, exclude=cosigned)
            put(f"race.2022-W23.{k}.{P}", wk.get("2022-W23", 0), "offices, co-signed excluded")

    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps(OUT, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
