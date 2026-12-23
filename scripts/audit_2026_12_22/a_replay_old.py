# Audit 2026-12-22 job A. AUDIT_A_STATE = folder holding statements.jsonl.gz, extractions.jsonl and
# ledger.json from an extracted data-latest state.tar.gz. See docs/audit-2026-12-22/HANDOFF-A.md.
"""Old-rule verdict today: origin/main verify.verify_talking_point on each PUBLISHED claim as stored,
against the current (2026-12-21 release) statements. usage: MAIN_SNAPSHOT REPLAY_NEW_JSON OUT"""
import os, gzip,json,sys,glob,os
sys.path.insert(0,sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
from pipeline import verify
STATE=os.environ["AUDIT_A_STATE"]
by_id={}
for l in gzip.open(f"{STATE}/statements.jsonl.gz","rt",encoding="utf-8"):
    s=json.loads(l); by_id[s["id"]]=s
old={}
for p in sorted(glob.glob(sys.argv[1]+"/data/derived/days/*.json")):
    rec=json.load(open(p,encoding="utf-8"))
    for party,tps in (rec.get("talking_points") or {}).items():
        for tp in tps or []:
            ok,reasons=verify.verify_talking_point(tp,by_id)
            old[(rec["day"] if "day" in rec else os.path.basename(p)[:-5],party,tp.get("label"))]=(ok,reasons)
rows=json.load(open(sys.argv[2],encoding="utf-8"))
cat={}
for r in rows:
    ok,reasons=old[(r["day"],r["party"],r["label"])]
    r["old_rule_today"]={"publish":ok,"reasons":reasons}
    if r["new"]["publish"]: c="kept"
    elif not ok: c="refused_already_by_old_rule_today"
    else:
        rs=" ".join(r["new"]["reasons"])
        c="refused_by_new_office_rule" if ("office-quorum" in rs or "receipt-binding" in rs) and "key-quorum" not in rs else "refused_other:"+rs[:60]
    r["category"]=c; cat[c]=cat.get(c,0)+1
json.dump(rows,open(sys.argv[3],"w",encoding="utf-8"),indent=1,ensure_ascii=False)
print(cat)
for r in rows:
    if r["category"]!="kept": print(r["category"],r["day"],r["party"],repr(r["label"]),"old-rule-today:",r["old_rule_today"]["reasons"][:2],"new:",r["new"]["reasons"][:2])
