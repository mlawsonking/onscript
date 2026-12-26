"""Early days of a real Congress against the DF rule. usage: replay.py N  (N = the new Congress)."""
import sys,os,json,pickle,time,tempfile,collections
from pathlib import Path
sys.path[:0]=['.','tests']
import _suite; os.environ['PRIVACY_TEST_SALT']=_suite.SUITE_SALT
_suite.arm(str(_suite.write_form_list(Path(tempfile.mkdtemp()))),None)
from pipeline import normalize,phrases,util,config
from pipeline.alexandria import congress_range
N=int(sys.argv[1]); S=sys.argv[2]; H='H:/onscript-data/'
A=H+'alexandria/shard-artifacts/run-51634247132/%d/x/alexandria/ledger-%d.json'
rm=json.load(open(S+'/roster.json',encoding='utf8')); rm=rm.get('members',rm)
t=time.time()
def keys(n):
    d=json.load(open(A%(n,n),encoding='utf8')); k={g:max((sum(v.get(p,0) for p in 'DRI') for v in e['daily'].values()),default=0) for g,e in d.items()}; return k
prior=keys(N-1); print(N,'prior ledger',len(prior),round(time.time()-t),flush=True)
final=set(keys(N)); print('final ledger',len(final),round(time.time()-t),flush=True)
start,end=congress_range(N); y=int(start[:4]); recs=[]
for m in (1,2,3):
    for r in util.iter_jsonl(Path(H+f'raw/congress-press/{y}-{m:02d}.jsonl')):
        if start<=(r.get('date') or '')[:10]<f'{y}-04-01': recs.append(r)
st=normalize.normalize_records(recs,run_id='replay',roster=rm); e=phrases.PhraseEngine()
by=collections.defaultdict(list)
for s in st:
    p=e._eligible(s)
    if p: by[s['published_at']].append((p,s))
print('statements',len(st),round(time.time()-t),flush=True)
df=collections.defaultdict(collections.Counter); docs=collections.Counter(); sync={}; days=[]; snaps=[]
for i,d in enumerate(sorted(by)):
    units=collections.defaultdict(set)
    for p,s in by[d]:
        docs[p]+=1; u=phrases._unit_key(s)
        for g,_ in phrases._doc_ngrams(s['text'],s,rm): df[p][g]+=1; units[(g,p)].add(u)
    for (g,p),u in units.items():
        if len(u)>=3: sync.setdefault(g,d)
    over={}
    for p in 'DRI':
        n=docs[p]
        if n<40: continue
        for g,c in df[p].items():
            if c/n>0.05 and (g in prior or g in sync): over.setdefault(g,[]).append((p,c,n))
    snaps.append((d,dict(docs),over))
pickle.dump(dict(N=N,snaps=snaps,prior=prior,final=final,sync=sync),open(S+f'/{N}.pkl','wb'))
print('done',len(snaps),'days',dict(docs),round(time.time()-t))
