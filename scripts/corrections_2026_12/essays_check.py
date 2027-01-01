"""Essay corrections, 2026-12-30: the corrected essays print what the reruns gave.

Reads the essays through the gated reader and compares each corrected sentence with the committed
machine output under docs/corrections-2026-12. Needs no data root. Exit 1 on a mismatch.

Run: C:/ProgramData/miniconda3/python.exe scripts/corrections_2026_12/essays_check.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from pipeline import site  # noqa: E402

DOCS = REPO / "docs" / "corrections-2026-12"


def read(name):
    return json.loads((DOCS / name).read_text(encoding="utf-8"))


essays = {e["slug"]: e["body"] for e in site.load_essays()}
F = {k: v["value"] for k, v in read("essays-friday-rerun.json").items()}
G = read("essays-peak-day.json")["receipts"]
friday, great = essays["friday-night-dump"], essays["great-intensification"]
BAND = [{k: F[f"B.core.len_band{q}.{k}"] for k in ("ratio", "friday_matches")} for q in range(1, 5)]
low, high = min(BAND, key=lambda b: b["ratio"]), max(BAND, key=lambda b: b["ratio"])
R = [f"{b['ratio']:.2f}" for b in BAND]
M = [b["friday_matches"] for b in BAND]
C = {H: {k: F[f"{H}.core.curly.{k}"] for k in ("ratio", "friday_matches", "ci_lo", "ci_hi")} for H in "AB"}
CB = {H: [F[f"{H}.core.curly.band{q}.ratio"] for q in range(1, 5)] for H in "AB"}
CURLY = [
    f"the Friday ratio is {C['A']['ratio']:.2f} in 2013 to 2020, on {C['A']['friday_matches']} Friday matches "
    f"(interval {C['A']['ci_lo']:.2f} to {C['A']['ci_hi']:.2f}), and {C['B']['ratio']:.2f} in 2021 onward, "
    f"on {C['B']['friday_matches']} (interval {C['B']['ci_lo']:.2f} to {C['B']['ci_hi']:.2f})",
    f"run from {min(CB['A']):.2f} to {max(CB['A']):.2f} and from {min(CB['B']):.2f} to {max(CB['B']):.2f}"]
ENTRY = [read("entries/31-friday-essay-figures.json")["resolution"]]
want = [(body, text) for body in (friday, ENTRY) for text in CURLY] + [
    (friday, f"2013 to 2020 between {F['A.core.loo.min']:.2f} and {F['A.core.loo.max']:.2f} and 2021 onward "
             f"between {F['B.core.loo.min']:.2f} and {F['B.core.loo.max']:.2f}"),
    (friday, f"showed {F['A.holiday.ratio']:.2f} in 2013 to 2020"),
    (friday, f"range from {F['A.core.len_quartile.min']:.2f} to {F['A.core.len_quartile.max']:.2f} in 2013 to 2020 "
             f"and from {low['ratio']:.2f} to {high['ratio']:.2f} in 2021 onward"),
    (friday, f"The highest of these, {high['ratio']:.2f}, is above the {F['reg.gate']} line. It rests on "
             f"{high['friday_matches']} Friday matches, far below the floor of {F['reg.power_floor_hits']} per half"),
    (friday, f"are {R[0]}, {R[1]}, {R[2]} and {R[3]}, on {M[0]}, {M[1]}, {M[2]} and {M[3]} Friday matches"),
    (friday, f"a range of {F['A.holiday.placebo_min_per100']:.2f} to {F['A.holiday.placebo_max_per100']:.2f}, "
             f"with {F['A.holiday.placebo_share_beating_pct']} percent"),
] + [(great, f"when {row['offices']} {'Republican' if row['party'] == 'R' else 'Democratic'} offices")
     for row in G.values()] + [
    (great, "With both sources the four counts are {}, {}, {} and {}.".format(
        *(row["offices_every_source"] for row in G.values())))]
bad = [text for body, text in want if not any(text in block for block in body)]
for body in (friday, great):
    if not any(block.startswith("Correction, December 30, 2026:") for block in body):
        bad.append("missing dated correction")
print(f"{len(want) + 2 - len(bad)} checks passed, {len(bad)} failed", *bad, sep="\n")
sys.exit(1 if bad else 0)
