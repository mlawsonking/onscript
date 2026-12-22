"""Audit B: recompute every figure of content/essays/friday-night-dump.json (S4.4).

This is also the rebuild of the essay's missing main script. The original pass scripts
(S4_4_pass1_extract.py, S4_4_pass2_analyze.py) were S4.4 scratch, never committed, and are not
among the recovered drafts under <data root>/drafts (checked 2026-12-22: no file and no text
reference by those names). This script is rebuilt from the registration alone:
data/reference/search/s4_4-registration.json (sha256 6cbee4a8...6b6d5, verified at start).
It imports nothing from pipeline/ or scripts/ (see corpus.py).

Estimator, as registered and as the essay states it:
  population  press-release records collected by 2026-07-10 (the July snapshot, corpus.py),
              dated 2013-01-01..2026-07-09, member bioguide and party present, 20+ words
              ([a-z']+ tokens of the lowercased text; title excluded)
  hits        non-overlapping matches of the lexicon's forms in the lowercased text, longest
              form first, word boundaries at alphanumeric ends, any whitespace between words
  rate        hits per statement, per weekday
  ratio       Friday rate / mean of the Monday..Thursday rates, per half
  halves      A 2013-01-01..2020-12-31, B 2021-01-01..2026-07-09
  CI          95% percentile interval, 2,000 resamples of calendar days within the half
Choices the registration leaves open are printed as ALT lines (e.g. counting statements with
at least one hit instead of hits). Every printed figure carries a key used by run_all.py.

Run: C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/essay_friday_night_dump.py [--json OUT]
Takes about 6 minutes (one pass over 2013-2026 monthly files plus resampling).
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
REG = REPO / "data" / "reference" / "search" / "s4_4-registration.json"
REG_SHA = "6cbee4a8bda77ce876de4be41184362bda758b26fc33ec93b4452142d636b6d5"
END = "2026-07-09"
SEED = 20261222
B_RESAMPLES = 2000
PLACEBO_SETS = 500

OUT: dict[str, object] = {}


def put(key, value, note=""):
    OUT[key] = {"value": value, "note": note}
    print(f"{key}\t{value}\t{note}")


def rx(forms):
    parts = []
    for f in sorted(set(forms), key=len, reverse=True):
        pat = r"\s+".join(re.escape(w) for w in f.split())
        lead = r"\b" if f[0].isalnum() else ""
        trail = r"\b" if f[-1].isalnum() else ""
        parts.append(lead + pat + trail)
    return re.compile("|".join(parts))


def half(d):
    if "2013-01-01" <= d <= "2020-12-31":
        return "A"
    if "2021-01-01" <= d <= END:
        return "B"
    return None


# ---------------------------------------------------------------- federal holidays (5 USC 6103)
def nth_weekday(y, m, wd, n):
    d = date(y, m, 1)
    d += timedelta(days=(wd - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def last_weekday(y, m, wd):
    d = date(y, m + 1, 1) - timedelta(days=1) if m < 12 else date(y, 12, 31)
    return d - timedelta(days=(d.weekday() - wd) % 7)


def observed(d):
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def federal_holidays(y):
    hs = [observed(date(y, 1, 1)), nth_weekday(y, 1, 0, 3), nth_weekday(y, 2, 0, 3),
          last_weekday(y, 5, 0), observed(date(y, 7, 4)), nth_weekday(y, 9, 0, 1),
          nth_weekday(y, 10, 0, 2), observed(date(y, 11, 11)), nth_weekday(y, 11, 3, 4),
          observed(date(y, 12, 25))]
    if y >= 2021:
        hs.append(observed(date(y, 6, 19)))
    return set(hs)


def holiday_eves(y0, y1):
    hol = set()
    for y in range(y0 - 1, y1 + 2):
        hol |= federal_holidays(y)
    eves = set()
    for h in hol:
        d = h - timedelta(days=1)
        while d.weekday() >= 5 or d in hol:
            d -= timedelta(days=1)
        eves.add(d.isoformat())
    return {e for e in eves if f"{y0}" <= e[:4] <= f"{y1}"}, {h.isoformat() for h in hol}


# ---------------------------------------------------------------- estimator pieces
def ratio(day_rows, wd_of=lambda r: r["wd"], hits="core", unit="n"):
    """Friday rate / mean Mon-Thu rate from per-day aggregates."""
    num, den = Counter(), Counter()
    for r in day_rows:
        wd = wd_of(r)
        num[wd] += r[hits]
        den[wd] += r[unit]
    rates = {wd: num[wd] / den[wd] for wd in range(5) if den[wd]}
    return rates[4] / (sum(rates[w] for w in range(4)) / 4), rates, num, den


def boot(days, hits="core", unit="n", reps=B_RESAMPLES, seed=SEED):
    rnd = random.Random(seed)
    vals = []
    for _ in range(reps):
        sample = [days[rnd.randrange(len(days))] for _ in range(len(days))]
        try:
            vals.append(ratio(sample, hits=hits, unit=unit)[0])
        except (KeyError, ZeroDivisionError):
            continue
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]


def day_table(stmts, key):
    """Aggregate statements to calendar days: n statements, words, hits per lexicon."""
    days = {}
    for s in stmts:
        d = days.setdefault(s["date"], {"wd": s["wd"], "n": 0, "words": 0, "core": 0,
                                         "core_any": 0, "pos": 0, "plac": 0, "broad": 0})
        d["n"] += 1
        d["words"] += s["nw"]
        d["core"] += s["core"]
        d["core_any"] += 1 if s["core"] else 0
        d["pos"] += s["pos"]
        d["plac"] += s["plac"]
        d["broad"] += s["broad"]
    return [v for v in days.values() if v["wd"] < 5]


def main(argv):
    raw = REG.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    assert sha == REG_SHA, f"registration changed: {sha}"
    reg = json.loads(raw.decode("utf-8"))
    lex = reg["lexicons"]
    core_forms = lex["core"]["forms"]
    put("reg.core_forms", len(core_forms), "forms in the registered core list")
    put("reg.sha256", sha)
    put("reg.recon_probe_forms", len(lex["recon_probe_NOT_prereg"]["forms"]))
    put("reg.power_floor_hits", 200, "registration power_floor rule text: '>= 200 Friday lexicon hits per half'")
    put("reg.gate", 1.5, "registration gate.primary: '>= 1.5x'")
    RX = {"core": rx(core_forms), "pos": rx(lex["positive_control"]["forms"]),
          "plac": rx(lex["placebo_lexicon"]["forms"]),
          "broad": rx(core_forms + lex["broad"]["adds"])}

    stmts = []
    hit_texts = {}  # index -> text, statements with a core hit (for leave-one-out)
    pre2013 = []
    dup_key = Counter()
    for r in corpus.records("2001-01", "2026-07", cutoff=corpus.JULY_SNAPSHOT_CUTOFF):
        d = (r.get("date") or "")[:10]
        if not d or d > END:
            continue
        bg, p = corpus.bioguide(r), corpus.party_letter(r)
        if not bg or not p:
            continue
        t = corpus.text_lower(r)
        nw = len(corpus.WORD_RE.findall(t))
        if d < "2013-01-01":
            pre2013.append((d[:4], bg, nw >= 20))
            continue
        if nw < 20:
            continue
        s = {"date": d, "wd": corpus.weekday(d), "half": half(d), "lane": corpus.lane(r),
             "party": p, "bg": bg, "nw": nw,
             "core": len(RX["core"].findall(t)), "pos": len(RX["pos"].findall(t)),
             "plac": len(RX["plac"].findall(t)), "broad": len(RX["broad"].findall(t)),
             "h": hashlib.blake2b(t.strip().encode(), digest_size=12).digest()}
        if s["core"]:
            hit_texts[len(stmts)] = t
        dup_key[(d, s["h"])] += 1
        stmts.append(s)

    dr = [s for s in stmts if s["party"] in "DR"]
    put("denominator.all_party", len(stmts), "20+ words, bioguide and any party, 2013-01-01..2026-07-09")
    put("denominator.D_R", len(dr), "ALT: same, D and R only")
    # The registration's span note counts the 2001-2012 press lane as "2,321 statements across
    # 12 distinct offices" with no length condition; the essay restates it. Primary = that
    # population (bioguide and party, any length); ALT adds the 20-word condition.
    put("pre2013.releases", len(pre2013), "2001-2012, bioguide and party, any length")
    put("pre2013.ALT_20words.releases", sum(1 for x in pre2013 if x[2]), "ALT: 20+ words")
    for lab, rows in (("", pre2013), ("ALT_20words.", [x for x in pre2013 if x[2]])):
        offices_by_year = defaultdict(set)
        for y, bg, _ in rows:
            offices_by_year[y].add(bg)
        put(f"pre2013.{lab}max_offices_any_year", max(len(v) for v in offices_by_year.values()))
        put(f"pre2013.{lab}distinct_offices", len({x[1] for x in rows}))

    res = {}
    for H in "AB":
        hs = [s for s in stmts if s["half"] == H]
        days = day_table(hs, H)
        rr, rates, num, den = ratio(days)
        res[H] = (hs, days)
        put(f"{H}.core.ratio", round(rr, 4))
        put(f"{H}.core.fri_hits", num[4], "hits (all matches) on Fridays")
        put(f"{H}.core.fri_releases", den[4])
        put(f"{H}.core.fri_per100", round(100 * rates[4], 4))
        put(f"{H}.core.monthu_per100", round(100 * sum(rates[w] for w in range(4)) / 4, 4),
            "mean of the four Mon-Thu rates")
        alt = ratio(days, hits="core_any")
        put(f"{H}.core.ALT_any.ratio", round(alt[0], 4), "ALT: statements with >=1 hit")
        put(f"{H}.core.ALT_any.fri_hits", alt[2][4], "ALT: Friday statements with >=1 hit")
        lo, hi = boot(days)
        put(f"{H}.core.ci_lo", round(lo, 4), f"{B_RESAMPLES}x day bootstrap, seed {SEED}")
        put(f"{H}.core.ci_hi", round(hi, 4))
        for lx in ("pos", "plac"):
            put(f"{H}.{lx}.ratio", round(ratio(days, hits=lx)[0], 4))
        b = ratio(days, hits="broad")
        put(f"{H}.broad.ratio", round(b[0], 4))
        put(f"{H}.broad.fri_hits", b[2][4])
        blo, bhi = boot(days, hits="broad")
        put(f"{H}.broad.ci_lo", round(blo, 4))
        put(f"{H}.broad.ci_hi", round(bhi, 4))
        put(f"{H}.core.per1k_words.ratio", round(ratio(days, unit="words")[0], 4),
            "hits per 1,000 words")
        # office-day unit: share of office-days carrying >= 1 hit
        od = {}
        for s in hs:
            k = (s["bg"], s["date"])
            od[k] = (s["wd"], od.get(k, (0, 0))[1] + s["core"])
        rows = [{"wd": wd, "n": 1, "hit": 1 if h else 0} for (wd, h) in od.values() if wd < 5]
        put(f"{H}.core.office_day.ratio", round(ratio(rows, hits="hit")[0], 4))
        # per party
        for P in "DR":
            put(f"{H}.core.party_{P}.ratio",
                round(ratio(day_table([s for s in hs if s["party"] == P], H))[0], 4))
        # length quartiles (cut points within the half)
        lens = sorted(s["nw"] for s in hs)
        cuts = [lens[int(len(lens) * q / 4)] for q in (1, 2, 3)]
        qr = []
        for q in range(4):
            lo_c = cuts[q - 1] if q else -1
            hi_c = cuts[q] if q < 3 else 10 ** 9
            sub = [s for s in hs if lo_c < s["nw"] <= hi_c]
            qr.append(ratio(day_table(sub, H))[0])
        put(f"{H}.core.len_quartile.min", round(min(qr), 4), "within-length-quartile Friday ratios")
        put(f"{H}.core.len_quartile.max", round(max(qr), 4))
        # single lane per half: A legacy; B the scraped lane. Until 2026-07-27 the scraped lane
        # held page_html too (provenance-seam essay), and the essay's "25,491 releases from our
        # scraper" in half A is exactly scraper + page_html, so scraped = scraper + page_html.
        ln = "legacy" if H == "A" else "scraped"
        lanes_in = ("legacy",) if H == "A" else ("scraper", "page_html")
        other = [s for s in hs if s["lane"] not in lanes_in]
        put(f"{H}.other_lane_rows", len(other), f"rows in half {H} not in lane {ln}")
        for o in ("legacy", "scraper", "page_html"):
            put(f"{H}.other_lane_rows.{o}", sum(1 for s in other if s["lane"] == o))
        lane_days = day_table([s for s in hs if s["lane"] in lanes_in], H)
        put(f"{H}.lane_{ln}.core.ratio", round(ratio(lane_days)[0], 4))
        llo, lhi = boot(lane_days)
        put(f"{H}.lane_{ln}.core.ci_lo", round(llo, 4))
        put(f"{H}.lane_{ln}.core.ci_hi", round(lhi, 4))
        put(f"{H}.lane_{ln}.pos.ratio", round(ratio(lane_days, hits="pos")[0], 4))

    # syndication collapse: identical text on the same day counted once
    dups = sum(c - 1 for c in dup_key.values() if c > 1)
    put("dup.rows_removed", dups, "same date and identical lowercased text, extra copies")
    seen = set()
    collapsed = []
    for s in stmts:
        k = (s["date"], s["h"])
        if k in seen:
            continue
        seen.add(k)
        collapsed.append(s)
    for H in "AB":
        put(f"{H}.core.dedup.ratio",
            round(ratio(day_table([s for s in collapsed if s["half"] == H], H))[0], 4))

    # leave one form out: re-match only the statements that had a core hit, then adjust the
    # half's per-day totals by the change (a removed form cannot create hits elsewhere)
    for H in "AB":
        hs, days = res[H]
        base = {}
        for s in hs:
            if s["wd"] < 5:
                d = base.setdefault(s["date"], {"wd": s["wd"], "n": 0, "core": 0})
                d["n"] += 1
                d["core"] += s["core"]
        idx = [i for i in hit_texts if stmts[i]["half"] == H and stmts[i]["wd"] < 5]
        vals = []
        for f in core_forms:
            rxf = rx([x for x in core_forms if x != f])
            adj = {k: dict(v) for k, v in base.items()}
            for i in idx:
                s = stmts[i]
                adj[s["date"]]["core"] += len(rxf.findall(hit_texts[i])) - s["core"]
            vals.append(ratio(list(adj.values()))[0])
        put(f"{H}.core.loo.min", round(min(vals), 4), f"{len(vals)} leave-one-form-out ratios")
        put(f"{H}.core.loo.max", round(max(vals), 4))

    # holiday-eve arm, half A
    hs, days = res["A"]
    eves, hols = holiday_eves(2013, 2020)
    byday = {}
    for s in hs:
        d = byday.setdefault(s["date"], [s["wd"], 0, 0])
        d[1] += 1
        d[2] += s["core"]
    ev = {d: v for d, v in byday.items() if d in eves}
    ev_rate = sum(v[2] for v in ev.values()) / sum(v[1] for v in ev.values())
    put("A.holiday.eve_per100", round(100 * ev_rate, 4), f"{len(ev)} eve days with statements")
    pool = {d: v for d, v in byday.items() if d not in eves and d not in hols and v[0] < 5}
    by_wd = defaultdict(list)
    for d, v in pool.items():
        by_wd[v[0]].append(d)
    base_num = base_den = 0.0
    mix = Counter(v[0] for v in ev.values())
    for wd, k in mix.items():
        n = sum(pool[d][1] for d in by_wd[wd])
        h = sum(pool[d][2] for d in by_wd[wd])
        base_num += k * h / n
        base_den += k
    put("A.holiday.ratio", round(ev_rate / (base_num / base_den), 4),
        "eve rate / same-weekday non-eve rate, weighted by the eves' weekday mix")
    rnd = random.Random(SEED)
    pl = []
    for _ in range(PLACEBO_SETS):
        pick = []
        for wd, k in mix.items():
            pick += rnd.sample(by_wd[wd], k)
        pl.append(sum(pool[d][2] for d in pick) / sum(pool[d][1] for d in pick))
    put("A.holiday.placebo_min_per100", round(100 * min(pl), 4), f"{PLACEBO_SETS} random date sets")
    put("A.holiday.placebo_max_per100", round(100 * max(pl), 4))
    put("A.holiday.placebo_share_beating_pct", round(100 * sum(1 for x in pl if x >= ev_rate) / len(pl), 4))

    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps(OUT, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
