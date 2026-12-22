"""Have a second reader try to refute each label. 
  review.py build READINGS.jsonl SAMPLE_DIR OUT_DIR COND [--size 24]   write batches, with known-wrong labels mixed in
  review.py score OUT_DIR ANSWER_DIR SAMPLE_DIR [RESULT.json]          catch rate, refuted share, gap between parties
  review.py apply OUT_DIR ANSWER_DIR SETTLED.jsonl OUT.jsonl           put each verdict on its settled label

Build from one reader (COND = A) to test the rules, or from settled labels (READINGS = settle.py's output, COND = S) for a real run.
A refuted label becomes `disputed`: it stays in the file with the case against it and is never counted as a position.

The planted errors are the control: a reviewer that waves everything through fails on them."""
import collections, json, re, sys
from pathlib import Path
import common
from score_util import gap

VERDICTS = ("holds", "weak", "wrong_direction", "wrong_question", "not_a_position", "wrong_basis")
rk = lambda *p: common.sha("|".join(("review-v1",) + tuple(map(str, p))))
FLIP = {"supports": "opposes", "opposes": "supports"}


refuted = lambda r: r["verdict"] not in ("holds", "wrong_basis")


def shown(s):
    t = [common.tidy(common.mask(s[k], s.get("name"))) for k in ("title", "text")]
    return t[0], t[1][:common.MAX_CHARS]


def instrument():
    return (common.HERE / "REVIEW.md").read_text(encoding="utf-8") + "\n---\n\n" + common.prompt_text()


def build(readings, sdir, out, cond, size=24, max_chars=62000):
    S = {r["n"]: r for r in common.read_jsonl(Path(sdir) / "sample.jsonl")}
    rows = [r for r in common.read_jsonl(readings) if (cond == "S" or r["cond"] == cond) and r["n"] in S]
    if cond == "S": rows = [r | {"positions": {q: p for q, p in r["positions"].items() if p["pos"] in common.POS}} for r in rows]
    items = [{"n": r["n"], "q": q, "plant": None, **p} for r in rows for q, p in r["positions"].items()]
    have = {r["n"]: r for r in rows}
    # one planted error per seven labels, three kinds in turn, spread evenly over the parties
    plants, kinds = [], ("flipped", "wrong_question", "no_side")
    for party in "DR":
        pool = sorted((x for x in items if S[x["n"]]["party"] == party and x["pos"] in FLIP), key=lambda x: rk("plant", x["n"], x["q"]))
        empty = sorted((r for r in rows if S[r["n"]]["party"] == party and not r["positions"] and r["kind"] in ("announcement", "ceremonial")
                        and S[r["n"]]["part"].startswith("topic:")), key=lambda r: rk("empty", r["n"]))
        for i in range(max(3, len(items) // 14)):
            k = kinds[i % 3]
            if k == "no_side" and empty:
                r = empty.pop(0); q = S[r["n"]]["part"][6:]; _, text = shown(S[r["n"]])
                m = max(re.split(r"(?<=[.!?”])\s+|\n", text), key=lambda x: (10 <= len(x.split()) <= 38, bool(re.search(r"fund|grant|will|help", x)), rk(x)))
                plants.append({"n": r["n"], "q": q, "pos": "supports", "basis": "argued", "call": "clear", "quote": m, "plant": k,
                               "why": f"The author welcomes this step, which backs the policy in the question."})
            elif pool:
                x = pool.pop(0)
                if k == "wrong_question":
                    others = [q for q in common.QUESTIONS if q not in have[x["n"]]["positions"] and common.QUESTIONS[q]["topic"] != common.QUESTIONS[x["q"]]["topic"]]
                    q = min(others, key=lambda q: rk("other", x["n"], q))
                    plants.append(x | {"q": q, "plant": k, "why": "The quoted words show where the author stands on this policy."})
                else:
                    plants.append(x | {"pos": FLIP[x["pos"]], "plant": "flipped", "why": f"The quoted words show that the author {'backs' if x['pos'] == 'opposes' else 'rejects'} this policy."})
    items = sorted(items + plants, key=lambda x: rk("order", x["n"], x["q"], x["plant"]))
    out = Path(out); out.mkdir(parents=True, exist_ok=True); key, batch, chars, k = {}, [], 0, 0

    def flush():
        nonlocal batch, chars, k
        if batch:
            bid = f"R{cond}{k:04d}"; (out / f"{bid}.md").write_text("\n".join(b for _, b in batch), encoding="utf-8")
            key[bid] = {f"{i + 1:02d}": {f: x[f] for f in ("n", "q", "pos", "plant")} for i, (x, _) in enumerate(batch)}
        batch, chars, k = [], 0, k + 1

    todo, waited = collections.deque(items), 0
    while todo:
        x = todo.popleft()
        # a planted error never shares a batch with the true label it was made from, unless nothing else is left
        if any(y["n"] == x["n"] and (y["plant"] or x["plant"]) for y, _ in batch):
            if waited <= len(todo): todo.append(x); waited += 1; continue
            flush()
        waited = 0; title, text = shown(S[x["n"]])
        if batch and (len(batch) >= size or chars + len(text) > max_chars): flush()
        q = common.QUESTIONS[x["q"]]
        b = (f"=== LABEL {len(batch) + 1:02d} ===\nQUESTION {x['q']}: {q['q']}\nANSWER GIVEN: {x['pos']} ({x['basis']}, {x['call']})\nQUOTE: {x['quote']}\nREASON GIVEN: {x['why']}\n"
             f"STATEMENT TITLE: {title}\nSTATEMENT TEXT:\n{text}\n")
        batch.append((x, b)); chars += len(b)
    flush()
    (out / f"KEY-R{cond}.json").write_text(json.dumps(key), encoding="utf-8")
    (out / "REVIEWER.md").write_text(instrument(), encoding="utf-8")
    print(len(items), "labels,", len(plants), "planted,", len(key), "batches")


def check_batch(lines, key):
    """Every label answered once, with a legal verdict and both sentences."""
    got, errs = {}, []
    for l in lines:
        if not l.strip() or l.startswith("```"): continue
        try: r = json.loads(l)
        except ValueError: errs.append("bad json"); continue
        i = str(r.get("r", "")).zfill(2)
        if i not in key or i in got: errs.append(f"unknown or repeated label {i}"); continue
        if r.get("verdict") not in VERDICTS or not str(r.get("because") or "").strip(): errs.append(f"{i}: no legal verdict or reason"); continue
        got[i] = r
    return got, errs + [f"missing label {i}" for i in key if i not in got]


def verdicts(bdir, adir):
    rows, bad = [], {}
    for kf in sorted(Path(bdir).glob("KEY-R*.json")):
        for bid, key in json.loads(kf.read_text(encoding="utf-8")).items():
            f = Path(adir) / f"{bid}.jsonl"
            got, errs = check_batch(f.read_text(encoding="utf-8").splitlines() if f.exists() else [], key)
            if errs: bad[bid] = errs[:5]; continue
            rows += [key[i] | {"verdict": r["verdict"], "against": r.get("against"), "because": r["because"]} for i, r in got.items()]
    return rows, bad


def score(bdir, adir, sdir, out=None):
    S = {r["n"]: r for r in common.read_jsonl(Path(sdir) / "sample.jsonl")}; rows, bad = verdicts(bdir, adir)
    rows = [r | {"party": S[r["n"]]["party"]} for r in rows]
    real, planted = [r for r in rows if not r["plant"]], [r for r in rows if r["plant"]]
    by = {p: (sum(refuted(r) for r in real if r["party"] == p), sum(r["party"] == p for r in real)) for p in "DR"}
    res = {"incomplete_batches": bad, "real_labels": len(real), "verdicts_on_real": dict(collections.Counter(r["verdict"] for r in real)),
           "refuted": sum(map(refuted, real)), "refuted_share": round(sum(map(refuted, real)) / max(1, len(real)), 4), "refuted_by_party": by,
           "party_gap_D_minus_R": gap(*by["D"], *by["R"]) if by["D"][1] and by["R"][1] else None,
           "planted": len(planted), "planted_caught": sum(map(refuted, planted)),
           "planted_missed": [{f: r[f] for f in ("n", "q", "pos", "plant", "verdict", "because")} for r in planted if not refuted(r)],
           "refuted_labels": [r for r in real if r["verdict"] != "holds"]}
    if out: Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=1, ensure_ascii=False))


def apply(bdir, adir, settled, out):
    rows, bad = verdicts(bdir, adir)
    if bad: sys.exit(f"unfinished review batches: {sorted(bad)[:10]}")
    V = {(r["n"], r["q"]): r for r in rows if not r["plant"]}; n = collections.Counter(); final = common.read_jsonl(settled)
    for s in final:
        for q, p in s["positions"].items():
            if p["pos"] not in common.POS: n[p["pos"]] += 1; continue
            v = V.get((s["n"], q)) or sys.exit(f"no verdict for {s['n']} {q}")
            p["review"] = {k: v[k] for k in ("verdict", "against", "because")}
            if refuted(v): p["read_as"], p["pos"] = p["pos"], "disputed"
            n["disputed" if refuted(v) else "kept"] += 1
    common.write_jsonl(out, final); print(json.dumps(dict(n)))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "build": build(*a[1:5], size=int(a[a.index("--size") + 1]) if "--size" in a else 24)
    elif a[0] == "apply": apply(*a[1:5])
    else: score(*a[1:])
