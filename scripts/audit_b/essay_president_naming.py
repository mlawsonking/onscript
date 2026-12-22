"""Audit B: recompute every figure of content/essays/president-naming.json (S2.9).

Independent of pipeline/ and scripts/ (see corpus.py). Estimator as the essay's provenance
states it:
  sitting president  term covering July 1: Obama 2013-2016, Trump 2017-2020, Biden 2021-2024,
                     Trump 2025-2026; in-party = the president's party (D, R, D, R)
  population         records collected by 2026-07-10 (corpus.JULY_SNAPSHOT_CUTOFF), dated
                     2013-01-03..2026-07-09, D or R member, 20+ words, in the year's home lane
                     (legacy for 2013-2020; the scraped lane for 2021-2026, which at the S2.9
                     within-lane rerun on 2026-07-17 still held page_html: the provenance-seam
                     essay says page_html was split out later, on 2026-07-27)
  count              tokens of [a-z']+ over the lowercased text equal to the surname
  rate               count / words * 1,000 per party and year; ratio = out-party / in-party
ALT keys print the choices the essay leaves open (ALT_scraper_only: page_html left out).

Run: C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/essay_president_naming.py [--json OUT]
About 4 minutes.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus  # noqa: E402

START, END = "2013-01-03", "2026-07-09"
PRES = {y: ("obama", "D") if y <= 2016 else ("trump", "R") if y <= 2020 else
        ("biden", "D") if y <= 2024 else ("trump", "R") for y in range(2013, 2027)}
NEWS_MARKS = ("in-the-news", "news-coverage", "in-the-media", "web.archive.org")
OUT: dict[str, object] = {}


def put(key, value, note=""):
    OUT[key] = {"value": value, "note": note}
    print(f"{key}\t{value}\t{note}")


SCRAPED = ("scraper", "page_html")


def in_home_lane(y, ln):
    return ln == "legacy" if y <= 2020 else ln in SCRAPED


def main(argv):
    # cell[(variant, year, party)] = [releases, words, mentions, possessive_straight]
    cell = defaultdict(lambda: [0, 0, 0, 0])
    for r in corpus.records("2013-01", "2026-07", cutoff=corpus.JULY_SNAPSHOT_CUTOFF):
        d = (r.get("date") or "")[:10]
        if not (START <= d <= END):
            continue
        p = corpus.party_letter(r)
        if p not in ("D", "R"):
            continue
        toks = corpus.words(r)
        if len(toks) < 20:
            continue
        y = int(d[:4])
        name = PRES[y][0]
        m = sum(1 for t in toks if t == name)
        poss = sum(1 for t in toks if t == name + "'s")
        ln = corpus.lane(r)
        url = (r.get("url") or "").lower()
        variants = []
        if in_home_lane(y, ln):
            variants.append("main")
            if not any(k in url for k in NEWS_MARKS):
                variants.append("nonews")
        if (y <= 2020 and ln == "legacy") or (y >= 2021 and ln == "scraper"):
            variants.append("ALT_scraper_only")
        if y <= 2020 and ln in SCRAPED:
            variants.append("scraper_pre2021")
        if y <= 2020 and ln == "scraper":
            variants.append("ALT_scraper_only_pre2021")
        if in_home_lane(y, ln) and any(k in url for k in NEWS_MARKS):
            cell[("newspages", y, p)][0] += 1
        for v in variants:
            c = cell[(v, y, p)]
            c[0] += 1
            c[1] += len(toks)
            c[2] += m
            c[3] += poss

    def rates(v, y, with_poss=False):
        out = {}
        for p in "DR":
            n, w, m, ps = cell[(v, y, p)]
            out[p] = 1000 * (m + (ps if with_poss else 0)) / w if w else float("nan")
        inp = PRES[y][1]
        outp = "R" if inp == "D" else "D"
        return out, out[outp] / out[inp] if out[inp] else float("inf"), inp, outp

    years = list(range(2013, 2027))
    tot_rel = sum(cell[("main", y, p)][0] for y in years for p in "DR")
    tot_words = sum(cell[("main", y, p)][1] for y in years for p in "DR")
    tot_m = sum(cell[("main", y, p)][2] for y in years for p in "DR")
    tot_poss = sum(cell[("main", y, p)][3] for y in years for p in "DR")
    put("total.releases", tot_rel)
    put("total.words", tot_words)
    put("total.mentions", tot_m, "counted surname mentions")
    put("total.possessive_straight", tot_poss, "surname + straight-apostrophe 's tokens")
    put("total.news_pages", sum(cell[("newspages", y, p)][0] for y in years for p in "DR"),
        "home-lane releases whose URL contains " + "/".join(NEWS_MARKS))

    for v, label in (("main", ""), ("nonews", "nonews."), ("poss", "poss."),
                     ("ALT_scraper_only", "ALT_scraper_only.")):
        ratios = {}
        for y in years:
            src = "main" if v == "poss" else v
            rr, ratio, inp, outp = rates(src, y, with_poss=(v == "poss"))
            ratios[y] = ratio
            if v == "main":
                put(f"{y}.rate.{outp}.out", round(rr[outp], 4))
                put(f"{y}.rate.{inp}.in", round(rr[inp], 4))
                put(f"{y}.releases.D", cell[("main", y, "D")][0])
                put(f"{y}.releases.R", cell[("main", y, "R")][0])
                put(f"{y}.ratio", round(ratio, 4))
        put(f"{label}years_out_higher", sum(1 for x in ratios.values() if x > 1))
        lo_y = min(ratios, key=ratios.get)
        hi_y = max(ratios, key=ratios.get)
        put(f"{label}ratio.min", round(ratios[lo_y], 4), f"year {lo_y}")
        put(f"{label}ratio.min_year", lo_y)
        put(f"{label}ratio.max", round(ratios[hi_y], 4), f"year {hi_y}")
        put(f"{label}ratio.max_year", hi_y)
        put(f"{label}ratio.median", round(statistics.median(ratios.values()), 4))

    # thin scraper archive before 2021
    agree = 0
    sizes = []
    for y in range(2013, 2021):
        n = cell[("scraper_pre2021", y, "D")][0] + cell[("scraper_pre2021", y, "R")][0]
        sizes.append(n)
        rr, ratio, _, _ = rates("scraper_pre2021", y)
        put(f"scraper_pre2021.{y}.ratio", round(ratio, 4), f"{n} releases")
        agree += 1 if ratio > 1 else 0
    put("scraper_pre2021.min_releases", min(sizes))
    put("scraper_pre2021.max_releases", max(sizes))
    put("scraper_pre2021.years_agree", agree)
    alt = [cell[("ALT_scraper_only_pre2021", y, "D")][0] + cell[("ALT_scraper_only_pre2021", y, "R")][0]
           for y in range(2013, 2021)]
    put("ALT_scraper_only_pre2021.min_releases", min(alt))
    put("ALT_scraper_only_pre2021.max_releases", max(alt))

    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps(OUT, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
