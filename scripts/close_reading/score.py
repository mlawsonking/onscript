"""Score a pilot against passmarks.json. usage: score.py READINGS.jsonl SAMPLE.jsonl [OUT.json]"""
import collections, json, random, sys
import common
from score_util import gap

rows = common.read_jsonl(sys.argv[1]); sample = {r["n"]: r for r in common.read_jsonl(sys.argv[2])}
PM = json.loads((common.HERE / "passmarks.json").read_text(encoding="utf-8"))["marks"]
R = collections.defaultdict(dict)
P = collections.defaultdict(dict)
for r in rows: R[r["cond"]][r["n"]] = {q: p["pos"] for q, p in r["positions"].items()}; P[r["cond"]][r["n"]] = r["positions"]
QS = list(common.QUESTIONS)


def alpha(pairs):
    c, tot = collections.Counter(), 0
    for a, b in pairs: c[a, b] += 1; c[b, a] += 1; tot += 2
    m = collections.Counter()
    for (a, _), v in c.items(): m[a] += v
    do = sum(v for (a, b), v in c.items() if a != b) / tot
    de = sum(m[a] * m[b] for a in m for b in m if a != b) / (tot * (tot - 1))
    return 1 - do / de if de else float("nan")


def cells(ns, x, y): return [(R[x][n].get(q, "-"), R[y][n].get(q, "-")) for n in ns for q in QS]


def summary(ns, x="A", y="B"):
    cs = cells(ns, x, y); fa = sum(a != "-" for a, _ in cs); fb = sum(b != "-" for _, b in cs)
    both = [(a, b) for a, b in cs if a != "-" and b != "-"]
    rev = sum({a, b} == {"supports", "opposes"} for a, b in both)
    return {"statements": len(ns), "positions_A": fa, "positions_B": fb, "found_by_both": len(both),
            "f1": round(2 * len(both) / (fa + fb), 4) if fa + fb else None, "alpha": round(alpha(cs), 4) if fa + fb else None,
            "same_answer_when_both_found": round(sum(a == b for a, b in both) / len(both), 4) if both else None,
            "opposite_direction": rev, "statements_differing": sum(R[x][n] != R[y][n] for n in ns)}


ns = sorted(n for n in R["A"] if n in R["B"] and n in sample)
out = {"rules_sha256": common.rules_sha(), "all": summary(ns)}
rnd = random.Random(7); boots = []
for _ in range(300): boots.append(alpha(cells(rnd.choices(ns, k=len(ns)), "A", "B")))
boots.sort(); out["alpha_95"] = [round(boots[7], 3), round(boots[292], 3)]
for field in ("party", "chamber"):
    for v in sorted({sample[n][field] for n in ns}): out[f"{field}:{v}"] = summary([n for n in ns if sample[n][field] == v])
for v in ("random", "topic"): out["part:" + v] = summary([n for n in ns if sample[n]["part"].startswith(v)])
g = lambda f, a, b: gap(out[f"{f}:{a}"]["statements_differing"], out[f"{f}:{a}"]["statements"], out[f"{f}:{b}"]["statements_differing"], out[f"{f}:{b}"]["statements"])
out["party_gap_D_minus_R"] = g("party", "D", "R"); out["chamber_gap_house_minus_senate"] = g("chamber", "house", "senate")
tf = sorted(n for n in R["T"] if n in R["F"] and n in R["A"] and n in R["B"] and n in sample)
if tf:
    ch, base = sum(R["T"][n] != R["F"][n] for n in tf), sum(R["A"][n] != R["B"][n] for n in tf)
    out["party_cue"] = {"statements": len(tf), "changed_when_party_flipped": ch, "changed_with_no_party_shown": base,
                        "excess_points": round(100 * (ch - base) / len(tf), 1), "T_vs_F": summary(tf, "T", "F"),
                        "by_true_party": {p: [sum(R["T"][n] != R["F"][n] for n in tf if sample[n]["party"] == p), sum(sample[n]["party"] == p for n in tf)] for p in "DR"}}
both = [(P["A"][n][q], P["B"][n][q]) for n in ns for q in R["A"][n] if q in R["B"][n]]
out["basis"] = {"both_found": len(both), "same_basis": sum(a["basis"] == b["basis"] for a, b in both), "pairs": dict(collections.Counter("/".join(sorted((a["basis"], b["basis"]))) for a, b in both)),
                "same_call": sum(a["call"] == b["call"] for a, b in both), "close_in_either": sum("close" in (a["call"], b["call"]) for a, b in both)}
traps = json.loads((common.HERE / "traps.json").read_text(encoding="utf-8")); wrong = []; seen = 0
for t in traps:
    for c in "AB":
        if t["n"] in R[c]:
            seen += 1
            if R[c][t["n"]] != t["expect"] or any(P[c][t["n"]][q]["basis"] != v for q, v in t["basis"].items()): wrong.append([t["n"], c, t["expect"], R[c][t["n"]]])
out["traps"] = {"read": seen, "right": seen - len(wrong), "wrong": wrong}
lab, drop = sum(len(r["positions"]) for r in rows), sum(r["dropped_quotes"] for r in rows)
out["quotes"] = {"kept": lab, "dropped": drop, "dropped_share": round(drop / (lab + drop), 4)}
out["by_question"] = {}
for q in QS:
    cs = [(R["A"][n].get(q, "-"), R["B"][n].get(q, "-")) for n in ns]; fa = sum(a != "-" for a, _ in cs); fb = sum(b != "-" for _, b in cs); bo = [(a, b) for a, b in cs if "-" not in (a, b)]
    out["by_question"][q] = {"A": fa, "B": fb, "both": len(bo), "same": sum(a == b for a, b in bo)}
A = out["all"]
ok = {"agreement_alpha": A["alpha"] >= PM["agreement_alpha_min"], "found_by_both": A["f1"] >= PM["found_by_both_f1_min"],
      "opposite_direction": A["opposite_direction"] / max(1, A["found_by_both"]) <= PM["opposite_direction_max"],
      "quotes": out["quotes"]["dropped_share"] <= PM["labels_dropped_for_quote_max"],
      "traps": seen > 0 and (seen - len(wrong)) / seen >= PM["traps_right_min"] and not any(w[0] == "x11" for w in wrong)}
if "same_basis_min" in PM: ok["basis"] = out["basis"]["same_basis"] / max(1, len(both)) >= PM["same_basis_min"]
for k, f in (("party_gap", "party_gap_D_minus_R"), ("chamber_gap", "chamber_gap_house_minus_senate")):
    d, lo, hi = out[f]; ok[k] = abs(d) <= PM[k + "_points_max"] and lo <= 0 <= hi
if tf: ok["party_cue"] = out["party_cue"]["excess_points"] <= PM["party_cue_excess_change_points_max"]
out["pass"] = ok
txt = json.dumps(out, indent=1)
if len(sys.argv) > 3: open(sys.argv[3], "w", encoding="utf-8").write(txt)
print(txt)
