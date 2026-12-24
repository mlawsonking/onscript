# Audit 2026-12-22 job A. AUDIT_A_STATE = folder holding statements.jsonl.gz, extractions.jsonl and
# ledger.json from an extracted data-latest state.tar.gz. See docs/audit-2026-12-22/HANDOFF-A.md.
"""Reproduce a published day's claim counts and compare them with a full-text count.

usage: python repro_day.py REPO DAY PARTY
REPO is the checkout whose pipeline/ is imported (worktree or a scratch copy of origin/main).
Reads data/state/statements.jsonl.gz and data/state/extractions.jsonl under REPO (junctioned to the
2026-12-21 data-latest release extract).
"""
import os, gzip, json, sys
from collections import defaultdict

repo, day, party = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, repo)
sys.stdout.reconfigure(encoding="utf-8")
from pipeline import boilerplate, cluster, config  # noqa: E402

stmts = [json.loads(l) for l in gzip.open(os.environ["AUDIT_A_STATE"]+"/statements.jsonl.gz", "rt", encoding="utf-8")]
by_id = {s["id"]: s for s in stmts}
ext = {}
for l in open(os.environ["AUDIT_A_STATE"]+"/extractions.jsonl", encoding="utf-8"):
    r = json.loads(l); ext[r["id"]] = r
pub = json.load(open(f"{repo}/data/derived/days/{day}.json", encoding="utf-8"))
man = json.load(open(f"{repo}/data/derived/manifest/assemble-{day}.json", encoding="utf-8"))
cut = man["generated_at"]
focus = [s for s in stmts if s["published_at"] == day and s.get("lane") == 1
         and (s.get("member") or {}).get("party") == party]
print(f"{day} {party}: focus statements now={len(focus)}, observed before assemble {cut}: "
      f"{sum(1 for s in focus if s.get('observed_at','') <= cut)}; in extraction cache: "
      f"{sum(1 for s in focus if s['id'] in ext)}; at 5-fragment cap: "
      f"{sum(1 for s in focus if len(ext.get(s['id'],{}).get('fragments',[]))>=5)}")

annotated = []
for s in focus:
    for f in ext.get(s["id"], {}).get("fragments", []):
        annotated.append({**f, "statement": s["id"], "joint_group": s.get("joint_group"),
                          "bioguide": (s.get("member") or {}).get("bioguide"), "source_text": s.get("text", "")})
tps = []  # cluster_day needs the CI-only privacy salt; not rebuilt here
rebuilt = {tp["label"]: tp for tp in tps}

def full(label, pre_cut_only=False):
    offices, rel, fams, units = set(), set(), set(), set()
    for s in focus:
        if pre_cut_only and s.get("observed_at", "") > cut:
            continue
        if boilerplate.contains_gram(s.get("text", ""), label):
            m = s.get("member") or {}
            offices.add(m.get("bioguide")); rel.add(s["id"])
            fams.add((s.get("document_family") or {}).get("family_id") or s.get("joint_group") or s["id"])
            units.add(s.get("joint_group") or m.get("bioguide"))
    return offices, rel, fams, units

print("published line:", pub["daily_lines"][party]["composite"][:260])
for tp in pub["talking_points"][party]:
    lab = tp["label"]
    rb = rebuilt.get(lab)
    o, r, f, u = full(lab)
    o2, *_ = full(lab, True)
    in_tp = set(tp["statements"])
    missed = [s for s in focus if s["id"] in r and s["id"] not in in_tp]
    capped = sum(1 for s in missed if len(ext.get(s["id"], {}).get("fragments", [])) >= 5)
    has_frag_with_label = sum(1 for s in missed if any(boilerplate.contains_gram(fr["text"], lab)
                                                      for fr in ext.get(s["id"], {}).get("fragments", [])))
    print(f"  {lab!r}: printed(member_count)={tp['member_count']} stored counts={tp['counts']} | "
          f"rebuilt-from-cache member_count={rb['member_count'] if rb else None} | FULL TEXT offices={len(o)} "
          f"releases={len(r)} families={len(f)} units={len(u)} (offices observed before assemble={len(o2)}) | "
          f"missed releases={len(missed)} of which at 5-cap={capped}, with a label-carrying fragment elsewhere={has_frag_with_label}")
