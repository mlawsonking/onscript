"""Essay corrections, 2026-12-30: can any reasonable reading of the Friday registration give the
figures the essay printed (leave-one-out 0.83 to 0.88 and 0.93 to 1.01, holiday eve 1.31, length
quartiles up to 1.11)?

The essay's own script is lost. scripts/audit_b/essay_friday_night_dump.py is the rebuild; this script
reuses its loader and lists each figure under the other choices the registration leaves open, so the
correction can say what depends on a choice. Ratios are Friday rate / mean Monday-to-Thursday rate.

Run: C:/ProgramData/miniconda3/python.exe scripts/corrections_2026_12/essays_friday_variants.py \
       --data H:/onscript-data --out docs/corrections-2026-12/essays-friday-variants.json \
       --rerun docs/corrections-2026-12/essays-friday-rerun.json
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
ap.add_argument("--data", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--rerun", type=Path, help="essays-friday-rerun.json: add the per-length-band figures to it")
args = ap.parse_args()
os.environ["ONSCRIPT_DATA_ROOT"] = str(args.data)
sys.path.insert(0, str(REPO / "scripts" / "audit_b"))
import corpus  # noqa: E402
import essay_friday_night_dump as F  # noqa: E402

FORMS = json.loads(F.REG.read_text(encoding="utf-8"))["lexicons"]["core"]["forms"]
PRINTED = {"A.loo": [0.83, 0.88], "B.loo": [0.93, 1.01], "A.holiday": 1.31, "A.quartiles": [0.78, 1.11]}


def ratio(rows):
    """rows: (weekday, hits, statements)."""
    num, den = Counter(), Counter()
    for wd, h, n in rows:
        num[wd] += h
        den[wd] += n
    return (num[4] / den[4]) / (sum(num[w] / den[w] for w in range(4)) / 4)


def main():
    allrx = F.rx(FORMS)
    one = {f: F.rx([f]) for f in FORMS}
    norm = {" ".join(f.split()): f for f in FORMS}
    stmts = []
    for r in corpus.records("2013-01", "2026-07", cutoff=corpus.JULY_SNAPSHOT_CUTOFF):
        d = (r.get("date") or "")[:10]
        if not ("2013-01-01" <= d <= F.END) or not corpus.bioguide(r) or not corpus.party_letter(r):
            continue
        t = corpus.text_lower(r)
        nw = len(corpus.WORD_RE.findall(t))
        if nw < 20:
            continue
        found = allrx.findall(t)
        alt = Counter(norm[" ".join(x.split())] for x in found)
        sep = Counter({f: len(one[f].findall(t)) for f in FORMS}) if found else Counter()
        folded = len(allrx.findall(t.replace("\u2019", "'").replace("\u2018", "'")))
        stmts.append((d, corpus.weekday(d), F.half(d), nw, len(found), alt, sep, len(t.split()), len(t), folded))
    out = {"printed": PRINTED, "statements": len(stmts), "variants": {}}
    V = out["variants"]
    for H in "AB":
        hs = [s for s in stmts if s[2] == H and s[1] < 5]
        base = Counter(s[1] for s in hs)
        def loo(count):
            got = []
            for f in FORMS:
                hits = Counter()
                for s in hs:
                    if s[4]:
                        hits[s[1]] += count(s, f)
                got.append(ratio([(w, hits[w], base[w]) for w in range(5)]))
            return [round(min(got), 4), round(max(got), 4)]
        V[f"{H}.loo.drop_matches_won_by_the_form"] = loo(lambda s, f: s[4] - s[5][f])
        V[f"{H}.loo.releases_with_any_other_form"] = loo(lambda s, f: 1 if s[4] - s[5][f] > 0 else 0)
        V[f"{H}.loo.each_form_counted_alone"] = loo(lambda s, f: sum(s[6].values()) - s[6][f])
    A = [s for s in stmts if s[2] == "A"]
    wk = [s for s in A if s[1] < 5]
    for name, col, pool, cut in (
            ("audit_words_all_days", 3, A, "right"), ("audit_words_weekdays", 3, wk, "right"),
            ("audit_words_all_days_cut_left", 3, A, "left"), ("space_words_all_days", 7, A, "right"),
            ("characters_all_days", 8, A, "right")):
        lens = sorted(s[col] for s in pool)
        cuts = [lens[len(lens) * q // 4] for q in (1, 2, 3)]
        qs = []
        for q in range(4):
            lo = cuts[q - 1] if q else -1
            hi = cuts[q] if q < 3 else 10 ** 9
            keep = (lambda x: lo < x <= hi) if cut == "right" else (lambda x: (lo if q else 0) <= x < hi)
            qs.append(round(ratio([(s[1], s[4], 1) for s in wk if keep(s[col])]), 4))
        V[f"A.quartiles.{name}"] = qs
    # Friday matches behind each length quarter, both periods (the rebuild's own cuts)
    out["length_quarters"] = {}
    for H in "AB":
        pool = [s for s in stmts if s[2] == H]
        lens = sorted(s[3] for s in pool)
        cuts = [-1] + [lens[len(lens) * q // 4] for q in (1, 2, 3)] + [10 ** 9]
        rows = [[s for s in pool if s[1] < 5 and cuts[q] < s[3] <= cuts[q + 1]] for q in range(4)]
        out["length_quarters"][H] = [
            {"words_over": cuts[q], "words_up_to": cuts[q + 1],
             "ratio": round(ratio([(s[1], s[4], 1) for s in rows[q]]), 8),
             "friday_matches": sum(s[4] for s in rows[q] if s[1] == 4),
             "friday_releases": sum(1 for s in rows[q] if s[1] == 4)} for q in range(4)]
    # The registered forms use the straight apostrophe, and the match does not see "i\u2019m sorry".
    # Same releases and same length bands, with curly apostrophes read as straight ones.
    out["curly_apostrophes_counted"] = {}
    for H in "AB":
        pool = [s for s in stmts if s[2] == H]
        lens = sorted(s[3] for s in pool)
        cuts = [-1] + [lens[len(lens) * q // 4] for q in (1, 2, 3)] + [10 ** 9]
        days = {}
        for s in pool:
            if s[1] < 5:
                v = days.setdefault(s[0], {"wd": s[1], "n": 0, "core": 0})
                v["n"] += 1
                v["core"] += s[9]
        lo, hi = F.boot(list(days.values()))
        got = {"ratio": round(ratio([(s[1], s[9], 1) for s in pool if s[1] < 5]), 8),
               "friday_matches": sum(s[9] for s in pool if s[1] == 4),
               "ci_lo": round(lo, 4), "ci_hi": round(hi, 4)}
        for q in range(4):
            band = [s for s in pool if s[1] < 5 and cuts[q] < s[3] <= cuts[q + 1]]
            got[f"band{q + 1}.ratio"] = round(ratio([(s[1], s[9], 1) for s in band]), 8)
            got[f"band{q + 1}.friday_matches"] = sum(s[9] for s in band if s[1] == 4)
        out["curly_apostrophes_counted"][H] = got
    # holiday eves, half A
    eves, hols = F.holiday_eves(2013, 2020)
    day = {}
    for s in A:
        v = day.setdefault(s[0], [s[1], 0, 0])
        v[1] += 1
        v[2] += s[4]
    ev = {d: v for d, v in day.items() if d in eves}
    rate = sum(v[2] for v in ev.values()) / sum(v[1] for v in ev.values())
    pool = {d: v for d, v in day.items() if d not in eves and d not in hols and v[0] < 5}
    mix = Counter(v[0] for v in ev.values())
    wd_pool = {w: [v for v in pool.values() if v[0] == w] for w in range(5)}
    wrate = {w: sum(v[2] for v in vs) / sum(v[1] for v in vs) for w, vs in wd_pool.items()}
    evn = Counter()
    for v in ev.values():
        evn[v[0]] += v[1]
    V["A.holiday.vs_same_weekdays_by_eve_days"] = round(rate / (sum(mix[w] * wrate[w] for w in mix) / sum(mix.values())), 4)
    V["A.holiday.vs_same_weekdays_by_eve_releases"] = round(rate / (sum(evn[w] * wrate[w] for w in evn) / sum(evn.values())), 4)
    V["A.holiday.vs_all_other_weekdays"] = round(rate / (sum(v[2] for v in pool.values()) / sum(v[1] for v in pool.values())), 4)
    by_wd = defaultdict(list)
    for d, v in pool.items():
        by_wd[v[0]].append(d)
    # how far the placebo extremes move with the random stream: 200 seeds of 500 sets each
    lows, highs, shares, means = [], [], [], []
    for seed in range(200):
        rnd = random.Random(seed)
        pl = []
        for _ in range(500):
            pick = [d for w, k in sorted(mix.items()) for d in rnd.sample(by_wd[w], k)]
            pl.append(sum(pool[d][2] for d in pick) / sum(pool[d][1] for d in pick))
        lows.append(min(pl)); highs.append(max(pl)); means.append(sum(pl) / 500)
        shares.append(sum(1 for x in pl if x >= rate) / 500)
    out["placebo_over_200_seeds"] = {
        "eve_days": len(ev), "eve_rate_per100": round(100 * rate, 4),
        "lowest_per100": [round(100 * min(lows), 4), round(100 * max(lows), 4)],
        "highest_per100": [round(100 * min(highs), 4), round(100 * max(highs), 4)],
        "share_at_or_above_eve_rate_pct": [round(100 * min(shares), 2), round(100 * max(shares), 2)],
        "eve_rate_inside_range_in": sum(1 for lo, hi in zip(lows, highs) if lo <= rate <= hi),
        "ratio_to_placebo_mean": [round(rate / max(means), 4), round(rate / min(means), 4)]}
    out["command"] = "scripts/corrections_2026_12/essays_friday_variants.py --data H:/onscript-data"
    args.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    if args.rerun:
        rerun = json.loads(args.rerun.read_text(encoding="utf-8"))
        for H, bands in out["length_quarters"].items():
            for q, band in enumerate(bands, 1):
                note = f"length band {q} of 4, half {H}, over {band['words_over']} up to {band['words_up_to']} words"
                for name in ("ratio", "friday_matches", "friday_releases"):
                    rerun[f"{H}.core.len_band{q}.{name}"] = {
                        "value": band[name], "note": note + "; essays_friday_variants.py --rerun"}
        for H, got in out["curly_apostrophes_counted"].items():
            for name, value in got.items():
                rerun[f"{H}.core.curly.{name}"] = {
                    "value": value, "note": "curly apostrophes read as straight; essays_friday_variants.py --rerun"}
        args.rerun.write_text(json.dumps(rerun, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


main()
