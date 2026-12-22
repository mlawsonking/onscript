"""Audit B: recompute the raw-mirror figures of content/essays/provenance-seam.json.

Independent of pipeline/ and scripts/ (see corpus.py). The essay's seam evidence is counted
straight from the monthly files, as its provenance says ("lane totals, monthly records, offices
and same-era party shares recomputed from the 303 raw mirror files"):
  lane       date_source of each record (legacy, scraper, page_html)
  offices    distinct member bioguide ids in the period
  party      member.party; party share = Democratic records / (D + R records)
  snapshot   records collected by 2026-07-10 (corpus.JULY_SNAPSHOT_CUTOFF), files 2001-01..2026-07
No word-count or party filter is applied unless the key says so. The verdict statistics the
essay copies from the search ledger (five-gram overlap, cycle tallies, hypothesis counts) need
the phrase shards and are not recomputed here; run_all.py marks them.

Run: C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/essay_provenance_seam.py [--json OUT]
About 3 minutes.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus  # noqa: E402

OUT: dict[str, object] = {}


def put(key, value, note=""):
    OUT[key] = {"value": value, "note": note}
    print(f"{key}\t{value}\t{note}")


def main(argv):
    files = list(corpus.month_files("2001-01", "2026-07"))
    put("mirror.files", len(files), f"{files[0].stem}..{files[-1].stem}")
    lanes = Counter()
    first_date, last_date = {}, {}
    month_lane = Counter()
    month_lane_offices = defaultdict(set)
    month_offices = defaultdict(set)
    year_party = Counter()
    year_party_offices = defaultdict(set)
    lane_party_1320 = Counter()
    jan3_legacy = 0
    c117 = Counter()
    c117_wordy = Counter()
    for r in corpus.records("2001-01", "2026-07", cutoff=corpus.JULY_SNAPSHOT_CUTOFF):
        d = (r.get("date") or "")[:10]
        ln = corpus.lane(r)
        lanes[ln] += 1
        if not d:
            continue
        first_date[ln] = min(first_date.get(ln, d), d)
        last_date[ln] = max(last_date.get(ln, d), d)
        ym = d[:7]
        bg = corpus.bioguide(r)
        p = corpus.party_letter(r)
        month_lane[(ym, ln)] += 1
        if bg:
            month_lane_offices[(ym, ln)].add(bg)
            month_offices[ym].add(bg)
        if ln == "legacy" and "2021-01-01" <= d <= "2021-01-03":
            month_lane[("2021-01-01..03", ln)] += 1
        if ln == "legacy" and d == "2021-01-03":
            jan3_legacy += 1
        y = d[:4]
        if p in ("D", "R"):
            year_party[(y, p)] += 1
            if bg:
                year_party_offices[(y, p)].add(bg)
            if "2013-01-01" <= d <= "2020-12-31":
                lane_party_1320[(ln, p)] += 1
        if "2021-01-03" <= d <= "2023-01-02":
            c117[ln] += 1
            if p in ("D", "R") and bg and len(corpus.words(r)) >= 20:
                c117_wordy[ln] += 1
    for ln in ("legacy", "scraper", "page_html", "unknown"):
        put(f"lane.{ln}.records", lanes[ln])
        if ln in first_date:
            put(f"lane.{ln}.first_date", first_date[ln])
            put(f"lane.{ln}.last_date", last_date[ln])
    put("legacy.2020-12.records", month_lane[("2020-12", "legacy")])
    put("legacy.2020-12.offices", len(month_lane_offices[("2020-12", "legacy")]))
    put("legacy.2021-01-01..03.records", month_lane[("2021-01-01..03", "legacy")])
    put("legacy.after_2021-01-03.records",
        sum(v for (ym, ln), v in month_lane.items() if ln == "legacy" and ym >= "2021-02"))
    for ym in ("2020-12", "2021-01", "2021-02"):
        put(f"all.{ym}.offices", len(month_offices[ym]), "distinct bioguide, all lanes")
    for y in ("2020", "2021"):
        for p in "DR":
            n = year_party[(y, p)]
            o = len(year_party_offices[(y, p)])
            put(f"{y}.{p}.records", n, "all lanes")
            put(f"{y}.{p}.offices", o)
            put(f"{y}.{p}.records_per_office", round(n / o, 4) if o else None)
    a_tot = sum(v for (ym, ln), v in month_lane.items()
                if "2013-01" <= ym <= "2020-12" and len(ym) == 7)
    a_leg = sum(v for (ym, ln), v in month_lane.items()
                if "2013-01" <= ym <= "2020-12" and len(ym) == 7 and ln == "legacy")
    b_tot = sum(v for (ym, ln), v in month_lane.items() if "2021-01" <= ym <= "2026-07" and len(ym) == 7)
    b_scr = sum(v for (ym, ln), v in month_lane.items()
                if "2021-01" <= ym <= "2026-07" and len(ym) == 7 and ln == "scraper")
    put("halfA.legacy_share_pct", round(100 * a_leg / a_tot, 4), "2013-2020, all records")
    put("halfB.scraper_share_pct", round(100 * b_scr / b_tot, 4), "2021-2026-07, all records")
    for ln in ("legacy", "scraper"):
        d_, r_ = lane_party_1320[(ln, "D")], lane_party_1320[(ln, "R")]
        put(f"share_D_1320.{ln}_pct", round(100 * d_ / (d_ + r_), 4), "D / (D+R) records, 2013-2020")
    gap = (100 * lane_party_1320[("legacy", "D")] / (lane_party_1320[("legacy", "D")] + lane_party_1320[("legacy", "R")])
           - 100 * lane_party_1320[("scraper", "D")] / (lane_party_1320[("scraper", "D")] + lane_party_1320[("scraper", "R")]))
    put("share_D_1320.gap_points", round(gap, 4))
    tot = sum(c117.values())
    put("c117.scraper_share_pct", round(100 * c117["scraper"] / tot, 4), "all records 2021-01-03..2023-01-02")
    tw = sum(c117_wordy.values())
    put("c117.ALT_statements.scraper_share_pct", round(100 * c117_wordy["scraper"] / tw, 4),
        "ALT: D/R, bioguide, 20+ words")
    put("c117.scraped_share_pct", round(100 * (c117["scraper"] + c117["page_html"]) / tot, 4),
        "scraper + page_html (page_html was folded into the scraped lane until 2026-07-27)")
    put("halfB.scraped_share_pct", round(100 * sum(v for (ym, ln), v in month_lane.items()
        if "2021-01" <= ym <= "2026-07" and len(ym) == 7 and ln in ("scraper", "page_html")) / b_tot, 4),
        "scraper + page_html")
    put("c117.legacy_records", c117["legacy"])
    put("c117.ALT_statements.legacy_records", c117_wordy["legacy"])
    put("legacy.2021-01-03.records", jan3_legacy)
    # figure p8-seam-lanes: monthly records per lane 2017-2022 (printed as axis values only)
    peak = max(((ym, v) for (ym, ln), v in month_lane.items()
                if ln == "legacy" and "2017-01" <= ym <= "2022-12" and len(ym) == 7), key=lambda x: x[1])
    put("legacy.monthly_max_2017_2022", peak[1], peak[0])
    ph = max(((ym, v) for (ym, ln), v in month_lane.items()
              if ln == "page_html" and "2017-01" <= ym <= "2022-12" and len(ym) == 7), key=lambda x: x[1])
    put("page_html.monthly_max_2017_2022", ph[1], ph[0])

    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps(OUT, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
