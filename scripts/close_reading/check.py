"""Check reader answers. usage: check.py BATCH_DIR ANSWERS OUT.jsonl
ANSWERS is one folder, or one per condition: A=dir1,T=dir1,F=dir1,B=dir2
A batch counts only if every statement is answered once with legal values. A label with no legal
basis or reason refuses the batch. A label whose quote isn't in the statement is dropped and counted. Safe to rerun: the output is rebuilt from the answer files each time."""
import collections, json, re, sys
from pathlib import Path
import common


PARTY = re.compile(r"\b(democrat|republican|gop|maga|left-wing|right-wing|liberal|conservative)", re.I)


def split(md):
    return {m.group(1): m.group(2) for m in re.finditer(r"=== STATEMENT (\d\d) ===\n(.*?)(?=\n=== STATEMENT \d\d ===\n|\Z)", md, re.S)}


def check_batch(md, answer_lines, key):
    texts, seen, rows, errs = split(md), set(), [], []
    for line in answer_lines:
        line = line.strip()
        if not line or line.startswith("```"): continue
        try: r = json.loads(line)
        except ValueError: errs.append("bad json"); continue
        i = str(r.get("s", "")).zfill(2)
        if i not in key: errs.append(f"unknown statement {i}"); continue
        if i in seen: errs.append(f"repeated statement {i}"); continue
        seen.add(i)
        if r.get("topic") not in common.TOPICS or r.get("kind") not in common.KINDS: errs.append(f"{i}: bad topic or kind"); continue
        pos, dropped, used = {}, 0, set()
        for p in r.get("positions") or []:
            q = p.get("q")
            if q not in common.QUESTIONS or p.get("pos") not in common.POS or q in used: errs.append(f"{i}: bad position {q}"); continue
            used.add(q)
            if p.get("basis") not in common.BASES or p.get("call") not in common.CALLS or not 4 <= len(str(p.get("why") or "").split()) <= 80:
                errs.append(f"{i}: {q} has no legal basis, call or reason"); continue
            if common.quote_ok(p.get("quote"), texts[i]):
                pos[q] = {k: p[k] for k in ("pos", "quote", "basis", "call", "why")}
                pos[q]["why_names_party"] = bool(PARTY.search(p["why"]) and not PARTY.search(p["quote"]))
            else: dropped += 1
        rows.append({"n": key[i], "topic": r["topic"], "kind": r["kind"], "positions": pos, "off_list": r.get("off_list") or None,
                     "dropped_quotes": dropped})
    errs += [f"missing statement {i}" for i in key if i not in seen]
    return rows, errs


def main():
    bdir, out = Path(sys.argv[1]), sys.argv[3]
    dirs = dict(x.split("=", 1) for x in sys.argv[2].split(",")) if "=" in sys.argv[2] else None
    rows, bad, stats = [], {}, collections.Counter()
    for kf in sorted(bdir.glob("KEY-*.json")):
        cond = kf.stem[4:]
        if dirs is not None and cond not in dirs: continue
        adir = Path(dirs[cond] if dirs else sys.argv[2]); pin = adir / "INSTRUMENT.json"
        model = json.loads(pin.read_text())["model"] if pin.exists() else None
        for bid, key in json.loads(kf.read_text(encoding="utf-8")).items():
            f = adir / f"{bid}.jsonl"
            if not f.exists(): stats["not_read"] += 1; continue
            got, errs = check_batch((bdir / f"{bid}.md").read_text(encoding="utf-8"), f.read_text(encoding="utf-8").splitlines(), key)
            if errs: bad[bid] = errs; continue
            for r in got: rows.append(r | {"cond": cond, "batch": bid, "model": model, "rules_version": common.VERSION, "rules_sha256": common.rules_sha()})
    ids = [(r["n"], r["cond"]) for r in rows]
    assert len(ids) == len(set(ids)), "a statement was counted twice"
    common.write_jsonl(out, rows)
    print(json.dumps({"readings": len(rows), "batches_refused": bad, "labels": sum(len(r["positions"]) for r in rows),
                      "reasons_naming_a_party": sum(p["why_names_party"] for r in rows for p in r["positions"].values()),
                      "labels_dropped_for_quote": sum(r["dropped_quotes"] for r in rows), **stats}, indent=1))


if __name__ == "__main__":
    main()
