# Audit 2026-12-22 job A. AUDIT_A_STATE = folder holding statements.jsonl.gz, extractions.jsonl and
# ledger.json from an extracted data-latest state.tar.gz. See docs/audit-2026-12-22/HANDOFF-A.md.
import os, gzip,json,sys,re
sys.path.insert(0,sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
from pipeline import boilerplate
day,party,label=sys.argv[2],sys.argv[3],sys.argv[4]
st=[json.loads(l) for l in gzip.open(os.environ["AUDIT_A_STATE"]+"/statements.jsonl.gz","rt",encoding="utf-8")]
f=[s for s in st if s["published_at"]==day and s.get("lane")==1 and s["member"].get("party")==party]
cut=json.load(open(sys.argv[1]+f"/data/derived/manifest/assemble-{day}.json"))["generated_at"]
def norm(t): return t.replace("\u2019","'").replace("\u2018","'")
for mode in ("exact tokens","apostrophe-folded","raw substring casefold, apostrophe-folded"):
  offs=set();offs_pre=set()
  for s in f:
    t=s.get("text","")
    if mode=="exact tokens": hit=boilerplate.contains_gram(t,label)
    elif mode=="apostrophe-folded": hit=boilerplate.contains_gram(norm(t),norm(label))
    else: hit=norm(label).lower() in re.sub(r"\s+"," ",norm(t).lower())
    if hit:
      offs.add(s["member"]["bioguide"])
      if s.get("observed_at","")<=cut: offs_pre.add(s["member"]["bioguide"])
  print(f"{label!r} {mode}: offices now={len(offs)} offices observed before assemble={len(offs_pre)}")
