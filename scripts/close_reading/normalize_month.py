"""Normalize one month with OnScript's own code. usage: normalize_month.py REPO RAW_DIR OUT_DIR YYYY-MM

RAW_DIR holds the month files of dwillis/congress-press at one fixed revision. Only the scraped instrument is kept:
docs/12 Law L1 bars mixing it with the import that stopped on 2021-01-03."""
import json, sys
from pathlib import Path
repo, raw, out, month = sys.argv[1:5]
sys.path.insert(0, repo)
from pipeline import normalize, roster  # noqa: E402

out = Path(out) / f"{month}.jsonl"
if out.exists(): sys.exit(0)
recs = [json.loads(l) for l in open(Path(raw) / f"{month}.jsonl", encoding="utf-8") if l.strip()]
recs = [r for r in recs if r.get("date_source") != "legacy"]
people, _ = roster.merge({}, recs)
rows = normalize.normalize_records(recs, run_id="close-read", roster=people)
out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp")
with open(tmp, "w", encoding="utf-8", newline="\n") as f:
    for s in rows: f.write(json.dumps(s) + "\n")
tmp.replace(out); print(month, len(recs), len(rows), flush=True)
