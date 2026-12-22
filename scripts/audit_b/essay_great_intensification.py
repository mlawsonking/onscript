"""Audit B: recompute what can be recomputed of content/essays/great-intensification.json.

Independent of pipeline/ and scripts/. The headline statistics (median ignition width and
lifespan per burst-start year, 11.33, 37.3 percent, burst counts, the bill-title rider) are
medians over every burst of every phrase in the per-lane phrase shards. The shards and the
phrase ledger were lost with the 2026-11-30 drive failure, and the phrase definition (n-gram
lengths, family merging, unit key with the member roster) lives in code, not in a
registration, so those are not recomputed here; run_all.py marks them.

What this script recomputes from the monthly files (legacy lane, July snapshot):
  coverage   statements, statements per day with statements, and members, 2013 and 2020;
             2013 counted from 2013-01-03, the first day of Congress 113 (the phrase series is
             built from per-Congress shards); ALT_from_jan1 counts from 2013-01-01
  receipts   for the four receipt phrases: use dates (any party), the burst holding the
             printed peak day (a burst ends when the phrase goes unused more than 14 days),
             its start, the peak-day count for the leading party, ignition width and lifespan
Peak-day count: the essay's sentences say "offices"; its estimator counts distinct source
units with a joint release once, through the project unit key, which needs the member roster
(not available here). This script prints distinct offices (bioguide ids) as the primary value
and distinct release texts as ALT. Where a joint release was sent by several offices, the unit
count can be lower than the office count.

Run: C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/essay_great_intensification.py [--json OUT]
About 3 minutes.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus  # noqa: E402
from phrase_days import PhraseIndex, bursts  # noqa: E402

RECEIPTS = {  # phrase: (leading party, printed peak day)
    "the employer mandate": ("R", "2013-07-17"),
    "50th anniversary of the march on": ("D", "2013-08-28"),
    "an additional 13 weeks of": ("D", "2020-03-27"),
    "nomination of judge": ("R", "2020-09-26"),
}
OUT: dict[str, object] = {}


def put(key, value, note=""):
    OUT[key] = {"value": value, "note": note}
    print(f"{key}\t{value}\t{note}")


def main(argv):
    idx = PhraseIndex(RECEIPTS)
    cov = defaultdict(lambda: {"n": 0, "days": set(), "members": set(),
                               "n_stmt": 0, "days_stmt": set(), "members_stmt": set()})
    for r in corpus.records("2013-01", "2021-01", cutoff=corpus.JULY_SNAPSHOT_CUTOFF):
        if corpus.lane(r) != "legacy":
            continue
        d = (r.get("date") or "")[:10]
        if not ("2013-01-01" <= d <= "2021-01-03"):
            continue
        bg, p = corpus.bioguide(r), corpus.party_letter(r)
        y = d[:4]
        if y == "2013" and d < "2013-01-03":
            y = "2013_jan1_2"
        c = cov[y]
        c["n"] += 1
        c["days"].add(d)
        if bg:
            c["members"].add(bg)
        if bg and p and len(corpus.words(r)) >= 20:
            c["n_stmt"] += 1
            c["days_stmt"].add(d)
            c["members_stmt"].add(bg)
        if bg and p:
            idx.add(d, p, bg, r.get("text") or "")
    j = cov["2013_jan1_2"]
    put("coverage.2013.ALT_from_jan1.records", cov["2013"]["n"] + j["n"])
    put("coverage.2013.ALT_from_jan1.per_day",
        round((cov["2013"]["n"] + j["n"]) / len(cov["2013"]["days"] | j["days"]), 4))
    for y in ("2013", "2020"):
        c = cov[y]
        put(f"coverage.{y}.records", c["n"], "legacy lane, all records")
        put(f"coverage.{y}.per_day", round(c["n"] / len(c["days"]), 4))
        put(f"coverage.{y}.members", len(c["members"]))
        put(f"coverage.{y}.ALT_stmt.records", c["n_stmt"], "ALT: bioguide, party, 20+ words")
        put(f"coverage.{y}.ALT_stmt.per_day", round(c["n_stmt"] / len(c["days_stmt"]), 4))
        put(f"coverage.{y}.ALT_stmt.members", len(c["members_stmt"]))
    for ph, (party, peak) in RECEIPTS.items():
        k = ph.replace(" ", "_")
        use_dates = [h[0] for h in idx.hits[ph]]
        runs = bursts(use_dates)
        run = next((b for b in runs if b[0] <= peak <= b[-1]), None)
        if run is None:
            put(f"receipt.{k}.found", 0, "printed peak day not inside any burst")
            continue
        per_day = idx.offices_by(ph, lambda d: d, party=party)
        units = defaultdict(set)
        for d, p, bg, nt in idx.hits[ph]:
            if p == party:
                units[d].add(nt)
        top = max(run, key=lambda d: per_day.get(d, 0))
        put(f"receipt.{k}.start", run[0])
        put(f"receipt.{k}.peak_day", top, "day of most offices of the leading party in the burst")
        put(f"receipt.{k}.peak_offices", per_day.get(peak, 0), f"{party} offices on {peak}")
        put(f"receipt.{k}.ALT_peak_distinct_texts", len(units.get(peak, ())),
            f"{party} distinct release texts on {peak}")
        put(f"receipt.{k}.ignition_days", (date.fromisoformat(peak) - date.fromisoformat(run[0])).days)
        put(f"receipt.{k}.lifespan_days", (date.fromisoformat(run[-1]) - date.fromisoformat(run[0])).days)

    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps(OUT, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
