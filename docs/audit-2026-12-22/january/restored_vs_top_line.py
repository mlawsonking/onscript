"""Would a phrase restored by the 5,000 minimum have led a published day? Replays the published days.
usage: restored_vs_top_line.py <state.tar.gz> <roster.json> <days dir>"""
import collections, glob, gzip, json, os, re, sys, tarfile, tempfile
from pathlib import Path
sys.path[:0] = [".", "tests"]
import _suite
os.environ["PRIVACY_TEST_SALT"] = _suite.SUITE_SALT
_suite.arm(str(_suite.write_form_list(Path(tempfile.mkdtemp()))), None)
from pipeline import attribution, boilerplate, eligibility, phrases
rm = json.load(open(sys.argv[2], encoding="utf8")); rm = rm.get("members", rm); e = phrases.PhraseEngine()
pub = {os.path.basename(f)[:10]: json.load(open(f, encoding="utf8")) for f in glob.glob(sys.argv[3] + "/2026-*.json")}
T = tarfile.open(sys.argv[1]); st = []
for l in gzip.open(T.extractfile("data/state/statements.jsonl.gz"), "rt", encoding="utf8"):
    s = json.loads(l); o = attribution.correct(s["member"]["bioguide"], s["url"], s["published_at"])
    if o: s["member"] = {**s["member"], **{k: o[k] for k in ("bioguide", "party")}}
    p = e._eligible(s)
    if p: st.append((p, s))
inds = [s for p, s in st if p == "I" and s["published_at"] >= "2025-01-03"]; I = collections.Counter()
for s in inds: I.update(g for g, _ in phrases._doc_ngrams(s["text"], s, rm))
over = {g for g, c in I.items() if c / len(inds) > .05}
W = re.compile(r"[a-z0-9]+(?:['’\-][a-z0-9]+)*"); probe = [(f" {g} ", g) for g in over]
df = collections.Counter(); n = collections.Counter(); u = collections.defaultdict(set)
for p, s in st:
    if s["published_at"] < "2025-01-03": continue
    n[p] += 1; t = " " + " ".join(W.findall(s["text"].lower())) + " "
    for a, g in probe:
        if a in t: df[(g, p)] += 1; u[(g, s["published_at"], p)].add(phrases._unit_key(s))
sync = {g for (g, d, p), v in u.items() if len(v) >= 3}
back = {g for g in sync if all(df[(g, p)] / n[p] <= .05 for p in "DR")}
shown = {g for g in back if not (boilerplate.is_boilerplate_ngram(g) or boilerplate.is_low_content(g) or boilerplate.is_weak_label(g))}
print("restored", len(back), "pass the display filters", len(shown), sorted(shown)[:40])
lead = []; table = 0; days = 0
for d, j in sorted(pub.items()):
    rows = [r for r in j.get("top_synchronized") or []]
    if not rows: continue
    days += 1; low = min(r["day_peak"] for r in rows)
    for p in "DR":
        top = max((r["day_peak"] for r in rows if r["party"] == p), default=None)
        for g in shown:
            k = len(u.get((g, d, p), ()))
            table += k > low
            if top and k > top and eligibility.eligible_for_surface(eligibility.classify_phrase(g, day=d), "daily_line"): lead.append((d, p, g, k, top))
print("days", days, "rows that would enter a day table", table, "party-days with a new top line", len({x[:2] for x in lead}), lead[:12])
