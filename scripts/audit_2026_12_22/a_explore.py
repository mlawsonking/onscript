# Audit 2026-12-22 job A. AUDIT_A_STATE = folder holding statements.jsonl.gz, extractions.jsonl and
# ledger.json from an extracted data-latest state.tar.gz. See docs/audit-2026-12-22/HANDOFF-A.md.
import json,sys,glob,os,collections
sys.path.insert(0,sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
from pipeline import config
from pipeline.phrase_window import public_phrase_window
D=sys.argv[1]+"/data/derived"
ev=json.load(open(D+"/phrase-evidence.json",encoding="utf-8"))["phrases"]
pages={}
for p in glob.glob(D+"/phrases/*.json"):
    d=json.load(open(p,encoding="utf-8"))
    if isinstance(d,dict) and d.get("ngram"): pages[d["slug"]]=d
c=collections.Counter()
for slug,r in ev.items():
    w=public_phrase_window(pages[slug]); row=[x for x in w["series"] if x["day"]==w["peak_day"]][0]
    for p in ("D","R"):
        s=int(row.get(p) or 0); e=int(r["counts"].get(p) or 0)
        if s!=e: c["party_mismatch_"+p]+=1
        if e<s: c["ev_lt_series_"+p]+=1
        if e>s: c["ev_gt_series_"+p]+=1
    if any(int(row.get(p) or 0)!=int(r["counts"].get(p) or 0) for p in ("D","R")): c["any_party_mismatch"]+=1
    mx=max(int(r["counts"].get(p) or 0) for p in ("D","R"))
    if mx<w["peak_units"]: c["ev_max_lt_peak"]+=1
    if mx>w["peak_units"]: c["ev_max_gt_peak"]+=1
    if r["grounded_units"]<w["peak_units"]: c["grounded_lt_peak"]+=1
print(dict(c))
fs=collections.Counter()
for s,d in pages.items():
    f=d.get("first_seen") or {}
    fs[("lane" in f or "corpus_start" in f, f.get("date","")>=config.STAGE1_EPOCH, bool(f.get("tie")))]+=1
print(fs)
print(collections.Counter(tuple(sorted((d.get("first_seen") or {}).keys())) for d in pages.values()).most_common(5))
