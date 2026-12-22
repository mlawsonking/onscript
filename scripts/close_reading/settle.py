"""Settle A and B into final labels. usage: settle.py READINGS.jsonl SAMPLE_DIR OUT.jsonl [--third DIR]

Both readers agree -> final. They differ -> a third blind reader (condition C) decides by majority of three.
No majority -> `unsettled`, which is published as unsettled and never counted as a position.
--third writes a sample of only the statements that need C, ready for batches.py."""
import collections, json, sys
from pathlib import Path
import common

rows = common.read_jsonl(sys.argv[1]); sample = {r["n"]: r for r in common.read_jsonl(Path(sys.argv[2]) / "sample.jsonl")}
R = collections.defaultdict(dict)
for r in rows: R[r["n"]][r["cond"]] = r
out, need = [], []
for n, s in sample.items():
    a, b, c = (R[n].get(k) for k in "ABC")
    if not (a and b): continue
    final, how = {}, collections.Counter()
    for q in sorted(set(a["positions"]) | set(b["positions"]) | set((c or {}).get("positions", {}))):
        votes = [(r["positions"].get(q) or {}).get("pos") for r in (a, b, c) if r]
        if votes[0] == votes[1]: pos, basis = votes[0], "two readers agree"
        elif c is None: need.append(n); pos, basis = "unsettled", "waiting for a third reader"
        else:
            top, k = collections.Counter(votes).most_common(1)[0]
            pos, basis = (top, "two of three readers") if k == 2 else ("unsettled", "three different answers")
        if pos is None: continue
        same = [r["positions"][q] for r in (a, b, c) if r and r["positions"].get(q, {}).get("pos") == pos]
        any_ = [r["positions"][q] for r in (a, b, c) if r and q in r["positions"]]
        src = (same or any_)[0]
        bases = {p["basis"] for p in same}
        final[q] = {"pos": pos, "quote": src["quote"], "why": src["why"], "settled_by": basis,
                    # the weakest basis and the most doubtful call win, so a label never looks firmer than a reader found it
                    "basis": max(bases or {src["basis"]}, key=common.BASES.index),
                    "call": "clear" if basis == "two readers agree" and all(p["call"] == "clear" for p in same) else "close"}
    out.append({k: s.get(k) for k in ("unit", "id", "url", "date", "bioguide", "party", "chamber", "offices", "cell", "cell_units", "cell_offices", "office_units", "n", "part")}
               | {"kind": a.get("kind") if a.get("kind") == b.get("kind") else "unsettled", "topic": a["topic"] if a["topic"] == b["topic"] else (c or {}).get("topic") or "unsettled", "positions": final,
                  "claim": "This statement contains the quoted words, which support this reading for the reason given.", "rules_version": a["rules_version"], "rules_sha256": a["rules_sha256"]})
assert len({r["unit"] for r in out}) == len(out), "a statement was counted twice"
common.write_jsonl(sys.argv[3], out)
need = sorted(set(need))
if "--third" in sys.argv:
    d = Path(sys.argv[sys.argv.index("--third") + 1]); d.mkdir(parents=True, exist_ok=True)
    common.write_jsonl(d / "sample.jsonl", [sample[n] for n in need])
print(json.dumps({"statements": len(out), "final_positions": sum(p["pos"] != "unsettled" for r in out for p in r["positions"].values()), "need_third_reader": len(need)}))
