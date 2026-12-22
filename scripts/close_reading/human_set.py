"""Pick the 60 statements a person judges blind. usage: human_set.py READINGS SAMPLE_DIR ITEMS.json KEY.json

44 where both readers found the same position (22 per party, every question at least once where it can be),
16 where neither reader found the position a keyword suggests (8 per party). The person sees no label and no party."""
import collections, json, random, sys
from pathlib import Path
import common, sample

S = {r["n"]: r for r in common.read_jsonl(Path(sys.argv[2]) / "sample.jsonl")}
R = collections.defaultdict(dict)
for r in common.read_jsonl(sys.argv[1]): R[r["cond"]][r["n"]] = r["positions"]
rk = lambda *p: common.sha("|".join(("human-v1",) + p))
pool = [(n, q) for n in S for q in common.QUESTIONS if (R["A"][n].get(q) or {}).get("pos") and (R["B"][n].get(q) or {}).get("pos") == R["A"][n][q]["pos"]]
used, want, items = set(), collections.Counter(D=22, R=22), []


def add(n, q, kind):
    used.add(n); items.append((n, q, kind))


for q in sorted(common.QUESTIONS, key=lambda q: (sum(x[1] == q for x in pool), q)):   # rarest question first
    c = sorted((x for x in pool if x[1] == q and x[0] not in used and want[S[x[0]]["party"]] > 0), key=lambda x: (-want[S[x[0]]["party"]], rk(*x)))
    if c: want[S[c[0][0]]["party"]] -= 1; add(*c[0], "position")
for x in sorted(pool, key=lambda x: rk(*x)):
    if x[0] not in used and want[S[x[0]]["party"]] > 0: want[S[x[0]]["party"]] -= 1; add(*x, "position")
none = collections.Counter(D=8, R=8)
for n in sorted(S, key=lambda n: rk(n)):
    p = S[n]["part"]
    if p.startswith("topic:") and n not in used and none[S[n]["party"]] > 0 and p[6:] not in R["A"][n] and p[6:] not in R["B"][n]:
        none[S[n]["party"]] -= 1; add(n, p[6:], "none")
items.sort(key=lambda x: rk("order", *x)); out, key = [], []
for i, (n, q, kind) in enumerate(items, 1):
    s = S[n]; title, text = (common.tidy(common.mask(s[k], s["name"])) for k in ("title", "text")); text = text[:common.MAX_CHARS]
    f = common.fold(text)
    if kind == "position":
        needle = " ".join(common.fold(R["A"][n][q]["quote"]).split()[:4]); at = f.find(needle); at = int(len(text) * at / max(1, len(f))) if at >= 0 else 0
    else:
        m = sample.HINTS[q].search(text); at = m.start() if m else 0
    a, b = max(0, at - 380), min(len(text), at + 480)
    a = 0 if a < 60 else text.find(" ", a) + 1; b = text.rfind(" ", 0, b) if b < len(text) else b
    Q = common.QUESTIONS[q]
    out.append({"i": i, "q": Q["q"], "in": Q["in"], "out": Q["out"], "title": title, "before": text[:a], "part": text[a:b], "after": text[b:]})
    key.append({"i": i, "n": n, "q": q, "party": s["party"], "chamber": s["chamber"], "label": R["A"][n][q]["pos"] if kind == "position" else "none"})
Path(sys.argv[3]).write_text("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in out) + "\n]\n", encoding="utf-8")
Path(sys.argv[4]).write_text(json.dumps({"rules_sha256": common.rules_sha(), "items": key, "items_sha256": common.sha(json.dumps(out, sort_keys=True))}, indent=0), encoding="utf-8")
print(len(out), collections.Counter((k["party"], k["label"]) for k in key), len({k["q"] for k in key}), "questions")
