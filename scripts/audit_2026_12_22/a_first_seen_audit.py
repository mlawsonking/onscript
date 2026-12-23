# Audit 2026-12-22 job A. AUDIT_A_STATE = folder holding statements.jsonl.gz, extractions.jsonl and
# ledger.json from an extracted data-latest state.tar.gz. See docs/audit-2026-12-22/HANDOFF-A.md.
import os
"""For phrase pages that print 'First recorded in our corpus: DATE by NAME' (first_seen without
lane/corpus_start, date >= epoch), find the earliest lane-1 D/R/I non-syndicated statement whose full
text carries the phrase (boilerplate.contains_gram). usage: REPO DERIVED_DIR [ledger]"""
import json,sys,glob,gzip,collections
sys.path.insert(0,sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
from pipeline import config, boilerplate
from pipeline.phrase_window import public_phrase_window
R=sys.argv[1]; D=sys.argv[2]
pages={}
for p in glob.glob(D+"/phrases/*.json"):
    d=json.load(open(p,encoding="utf-8"))
    if isinstance(d,dict) and d.get("ngram"): pages[d["slug"]]=d
def shows_first_recorded(d):
    fs=d.get("first_seen") or {}; w=public_phrase_window(d)
    return bool(w["series"]) and fs.get("date","")>=config.STAGE1_EPOCH
old=[s for s,d in pages.items() if shows_first_recorded(d) and "lane" not in d["first_seen"] and "corpus_start" not in d["first_seen"]]
allfs=[s for s,d in pages.items() if shows_first_recorded(d)]
targets={pages[s]["ngram"]:s for s in allfs}
bylen=collections.defaultdict(set)
for g in targets: bylen[len(g.split())].add(g)
earliest={}
for line in gzip.open(os.environ["AUDIT_A_STATE"]+"/statements.jsonl.gz","rt",encoding="utf-8"):
    s=json.loads(line)
    if s.get("lane")!=1 or s.get("syndicated") or (s.get("member") or {}).get("party") not in config.ALL_PARTIES: continue
    day=s["published_at"]
    for toks in boilerplate.sentences(s.get("text","")):
        for n,gs in bylen.items():
            for i in range(len(toks)-n+1):
                g=" ".join(toks[i:i+n])
                if g in gs and (g not in earliest or day<earliest[g]): earliest[g]=day
def late(slugs):
    return [s for s in slugs if pages[s]["ngram"] in earliest and earliest[pages[s]["ngram"]]<pages[s]["first_seen"]["date"]]
lo=late(old); la=late(allfs)
print(f"old-format 'First recorded in our corpus' pages: {len(old)}; date later than earliest full-text use: {len(lo)}")
print(f"all pages printing a corpus first date: {len(allfs)}; later than earliest full-text use: {len(la)}")
print("examples:",[(pages[s]['ngram'],pages[s]['first_seen']['date'],earliest[pages[s]['ngram']]) for s in lo[:3]])
json.dump({"old":old,"old_late":lo,"all_late":la},open("first_seen_audit_%s.json"%(sys.argv[3] if len(sys.argv)>3 else "x"),"w"))
