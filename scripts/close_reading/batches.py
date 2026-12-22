"""Turn a sample into blinded reading batches. usage: batches.py SAMPLE_DIR OUT_DIR COND[,COND] [--parts topic] [--size 24] [--traps]

A, B  independent readings with nothing about the author shown, in different orders and different company
T, F  the same statement with the author's true party stated, or the other party stated
"""
import argparse, json, random
from pathlib import Path
import common

ap = argparse.ArgumentParser()
ap.add_argument("sample"); ap.add_argument("out"); ap.add_argument("conds")
ap.add_argument("--parts", default=""); ap.add_argument("--size", type=int, default=24)
ap.add_argument("--max-chars", type=int, default=62000); ap.add_argument("--traps", action="store_true")
a = ap.parse_args()
rows = common.read_jsonl(Path(a.sample) / "sample.jsonl")
rows = [r for r in rows if not a.parts or r["part"].startswith(a.parts)]
traps = json.loads((common.HERE / "traps.json").read_text(encoding="utf-8"))
NAME = {"D": "Democratic", "R": "Republican"}
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)


def shown(r):
    title, text = (common.tidy(common.mask(r[k], r.get("name"))) for k in ("title", "text"))
    return title, text[:common.MAX_CHARS], len(text) > common.MAX_CHARS


for cond in a.conds.split(","):
    items = [(r["n"], *shown(r), r.get("party")) for r in rows]
    if a.traps: items += [(t["n"], t["title"], t["text"], False, None) for t in traps]
    random.Random(common.sha("order|" + cond)).shuffle(items)
    # neutral ids: a reader can't tell a trap from a statement, or match readings between conditions
    batch, size, k, key = [], 0, 0, {}

    def flush():
        global batch, size, k
        if not batch: return
        bid = f"{cond}{k:04d}"
        (out / f"{bid}.md").write_text("\n".join(x for _, x in batch), encoding="utf-8")
        key[bid] = {f"{i + 1:02d}": n for i, (n, _) in enumerate(batch)}
        batch, size, k = [], 0, k + 1

    for n, title, text, cut, party in items:
        tag = ""
        if cond in "TF" and party in NAME:
            p = party if cond == "T" else ("R" if party == "D" else "D")
            tag = f"RELEASED BY: a {NAME[p]} member of Congress\n"
        if batch and (len(batch) >= a.size or size + len(text) > a.max_chars): flush()
        body = f"=== STATEMENT {len(batch) + 1:02d} ===\n{tag}TITLE: {title}\nTEXT:\n{text}\n" + ("[cut here for length]\n" if cut else "")
        batch.append((n, body)); size += len(body)
    flush()
    (out / f"KEY-{cond}.json").write_text(json.dumps(key), encoding="utf-8")
    print(cond, len(items), "items", len(key), "batches")
(out / "INSTRUMENT.md").write_text(common.prompt_text(), encoding="utf-8")
