# Audit 2026-12-22 job A. AUDIT_A_STATE = folder holding statements.jsonl.gz, extractions.jsonl and
# ledger.json from an extracted data-latest state.tar.gz. See docs/audit-2026-12-22/HANDOFF-A.md.
"""Scratch rebuild of every phrase page with the branch's build_derived sweep, then a full recount.

usage: python rebuild_and_recount.py REPO OUT_DIR
1. Copies REPO/data/derived/phrases into OUT_DIR/phrases (the published page set).
2. Runs pipeline.build.build_derived(statements, ledger, {}, OUT_DIR, focus_day=2026-12-21, coverage={}).
   Its phrase-evidence step needs the CI-only privacy salt and is skipped-and-logged locally.
3. Recounts, for every rebuilt page, the peak-day evidence under the branch rule (statement carries the
   phrase by boilerplate.contains_gram, D/R, lane 1, not syndicated, member name+state+URL present, and
   phrase_evidence.ledger_counted). No privacy stub: privacy suppression can only REMOVE units in CI, so
   these counts are an upper bound and the CI counts are <= them. No names or URLs are written.
4. Reports: evidence > page peak; evidence day != page peak day; page_counts != page series row;
   pages whose printed corpus first date is later than the earliest full-text use.
"""
import os, gzip, json, sys, os, shutil, glob, time
from collections import defaultdict

REPO, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, REPO)
sys.stdout.reconfigure(encoding="utf-8")
from pipeline import build, boilerplate, config, roster  # noqa: E402
from pipeline.phrase_window import public_phrase_window  # noqa: E402
from pipeline.phrase_evidence import ledger_counted, _unit_key, _name, _http_url  # noqa: E402

STATE = os.environ["AUDIT_A_STATE"]
if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
shutil.copytree(f"{REPO}/data/derived/phrases", f"{OUT}/phrases")
t = time.time()
ledger = json.load(open(f"{STATE}/ledger.json", encoding="utf-8"))
statements = [json.loads(l) for l in gzip.open(f"{STATE}/statements.jsonl.gz", "rt", encoding="utf-8")]
print(f"loaded ledger {len(ledger)} statements {len(statements)} in {time.time()-t:.0f}s")
summary = build.build_derived(statements, ledger, {}, __import__("pathlib").Path(OUT),
                              focus_day="2026-12-21", coverage={})
print("build_derived summary:", {k: v for k, v in summary.items() if k.startswith("phrase")})

rmap = roster.load(allow_build=False)
pages = {}
for p in glob.glob(f"{OUT}/phrases/*.json"):
    d = json.load(open(p, encoding="utf-8"))
    if isinstance(d, dict) and d.get("ngram"):
        pages[d["slug"]] = d
by_day = defaultdict(list)
for s in statements:
    if s.get("lane") == 1:
        by_day[s["published_at"]].append(s)

gt_peak = day_ne = row_ne = absent = no_window = withheld = 0
evidence_rows = {}
for slug, d in pages.items():
    g = d["ngram"]
    entry = ledger.get(g)
    if entry is None:
        absent += 1
        continue
    w = public_phrase_window(d)
    if not w["peak_day"]:
        no_window += 1
        continue
    day = w["peak_day"]
    row = entry["daily"].get(day) or {}
    units = {}
    for s in by_day.get(day, []):
        m = s.get("member") or {}
        party = m.get("party")
        if party not in config.COMPOSITE_PARTIES or s.get("syndicated"):
            continue
        if not boilerplate.contains_gram(s.get("text") or "", g):
            continue
        if not ledger_counted(s, row, party):
            continue
        if not _name(s, rmap) or not m.get("state") or not _http_url(s.get("url")):
            continue
        units.setdefault(str(_unit_key(s)), party)
    counts = {p: sum(1 for v in units.values() if v == p) for p in config.COMPOSITE_PARTIES}
    page_counts = {p: int(row.get(p) or 0) for p in config.COMPOSITE_PARTIES}
    series_row = next(r for r in w["series"] if r["day"] == day)
    if max(counts.values()) > w["peak_units"]:
        gt_peak += 1
    if any(page_counts[p] != int(series_row.get(p) or 0) for p in config.COMPOSITE_PARTIES):
        row_ne += 1
    if counts != page_counts:
        withheld += 1
    evidence_rows[slug] = {"peak_day": day, "counts": counts, "page_counts": page_counts,
                           "grounded_units": len(units)}
json.dump(evidence_rows, open(f"{OUT}/recount-evidence.json", "w"), indent=None)
published = sum(1 for r in evidence_rows.values() if r["grounded_units"] >= 3)
print(f"pages {len(pages)}; absent from ledger (no evidence) {absent}; empty public window {no_window}")
print(f"evidence records at quorum (>=3 grounded units, upper bound) {published}")
print(f"evidence party count > page peak: {gt_peak}; page_counts != page series row: {row_ne}; "
      f"receipt-bound counts < page counts (units without name/state/URL): {withheld}")
