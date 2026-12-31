"""Correction 24: the bill-and-committee name index was a month old.

  PY scripts/corrections_2026_12/names_and_totals_name_index.py --out <json>

Compares the 2026-11-23 tables (commit ea2324f16) with the tables committed now, using
scripts/nomenclature_refresh_diff.py. Unit: one published item = one day, party, surface and phrase.
Window: 2026-07-27 to 2026-12-22, the last day assembled with the old tables (each day's symmetry record
names the version used). Days after it are checked too. Index names are counted, never listed.
"""
from __future__ import annotations

import argparse
import html
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
import nomenclature_refresh_diff as N  # noqa: E402
from pipeline import config  # noqa: E402

OLD = "ea2324f16"
FILES = ("bill-titles-119.json", "committee-names.json", "verdicts-119.json")


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    new = config.REFERENCE / "nomenclature"
    with tempfile.TemporaryDirectory() as tmp:
        old = Path(tmp)
        for name in FILES:
            (old / name).write_text(git("show", f"{OLD}:data/reference/nomenclature/{name}"), encoding="utf-8")
        tables = N.diff_tables(old, new, 119)
        window = N.measure(old, new, 119, "2026-07-27", "2026-12-22")
        after = N.measure(old, new, 119, "2026-12-23")
    versions = {}
    for path in sorted((REPO / "data/derived/symmetry").glob("20*.json")):
        v = json.loads(path.read_text(encoding="utf-8"))["parties"]["D"].get("nomenclature_index_version")
        if v:
            versions.setdefault(v, []).append(path.stem)
    for c in window["changes"]:
        record = json.loads((REPO / f"data/derived/days/{c['day']}.json").read_text(encoding="utf-8"))
        post = json.loads((REPO / f"data/derived/manifest/post-{c['day']}.json").read_text(encoding="utf-8"))
        page = html.unescape((REPO / f"site/public/day/{c['day']}.html").read_text(encoding="utf-8"))
        party = c["party"]
        c["in_daily_line"] = N._fold(c["phrase"]) in N._fold(str((record["daily_lines"].get(party) or {}).get("composite")))
        c["on_day_page"] = N._fold(c["phrase"]) in N._fold(page)
        c["posted_to_bluesky"] = any(
            r.get("posted") and r["party"] == party and N._fold(c["phrase"]) in N._fold(" ".join(r.get("thread") or []))
            for r in post.get("results") or [])
    v = tables["verdicts"]
    report = {
        "command": "names_and_totals_name_index.py", "repo_commit": git("rev-parse", "--short", "HEAD").strip(),
        "index_versions_used_by_day": {k: [d[0], d[-1], len(d)] for k, d in versions.items()},
        "tables": {k: {x: (len(y) if isinstance(y, list) else y) for x, y in tables[k].items()} for k in tables},
        "window": window, "items_checked": sum(window["items_by_surface"].values()),
        "distinct_phrases_changed": sorted({c["phrase"] for c in window["changes"]}),
        "after_refresh_changes": len(after["changes"]), "after_refresh_items": sum(after["items_by_surface"].values()),
    }
    a.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(report["index_versions_used_by_day"], v["old_counts"], v["new_counts"])
    print(window["items_by_surface"], report["items_checked"], "after", report["after_refresh_items"], report["after_refresh_changes"])
    for c in window["changes"]:
        print(c)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
