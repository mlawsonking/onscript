"""Correction 23: party totals one office too high in December 2026.

  PY scripts/corrections_2026_12/names_and_totals_party_totals.py --out <json>

Unit: offices of one party listed on one day. Estimator: denominators.eligible_count for each day and party with
the roster file before the refresh (parent of commit ebe0e17f9) and the one committed now, against the total stored
in data/derived/symmetry. Window: every committed day. A page prints a total when its HTML holds "of <total> (".
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from pipeline import denominators as D  # noqa: E402

OLD = "ebe0e17f9^"
ROSTER = "data/reference/date-effective-roster.json"


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    old, new = json.loads(git("show", f"{OLD}:{ROSTER}")), json.loads((REPO / ROSTER).read_text(encoding="utf-8"))
    changes, other_changes = [], 0
    for bio in sorted(set(old["offices"]) | set(new["offices"])):
        x, y = (t["offices"].get(bio, {}).get("intervals") for t in (old, new))
        if x != y:
            if {k: v for k, v in (x or [{}])[-1].items() if k != "official_url"} == {
                    k: v for k, v in (y or [{}])[-1].items() if k != "official_url"}:
                other_changes += 1      # a web address or an old term; no December total depends on it
                continue
            changes.append({"name": (new["offices"].get(bio) or old["offices"][bio])["name"], "bioguide": bio,
                            "old_last": (x or [None])[-1], "new_last": (y or [None])[-1]})
    days, compared = [], []
    for path in sorted((REPO / "data/derived/symmetry").glob("20*.json")):
        day = path.stem
        parties = json.loads(path.read_text(encoding="utf-8"))["parties"]
        for party in ("D", "R"):
            stored = D.party_denominator(parties.get(party))[0]
            was, now = (D.eligible_count(day, party, roster_table=t) for t in (old, new))
            n, o = now["eligible_caucus_offices"], was["eligible_caucus_offices"]
            row = {"day": day, "party": party, "stored": stored, "old_roster": o, "new_roster": n}
            if o != n and stored is not None:
                compared.append(row)
            # Days before 2026-11-20 store another total for another reason (corr-2026-11-21-delegates...).
            if stored is None or stored == n or stored != o:
                continue
            page = REPO / "site/public/day" / f"{day}.html"
            html = page.read_text(encoding="utf-8") if page.exists() else ""
            counts = [int(v) for v in re.findall(rf'(\d+)(?:</span>)?(?: <span class="faint">)?(?:&middot; \d+ )?\s*of {stored} \(', html)]
            row.update(page=page.exists(), printed_times=len(re.findall(rf"of {stored} \(", html)),
                       largest_count=max(counts, default=None))
            if counts and n:
                row["largest_share_change_points"] = round(100 * (max(counts) / n - max(counts) / stored), 4)
            row["printed_shares"] = len(counts)
            row["shares_whose_printed_decimal_changes"] = sum(
                round(100 * c / n, 1) != round(100 * c / stored, 1) for c in counts)
            days.append(row)
    phrase_pages = []
    stale = {(r["day"], r["party"]): r["stored"] for r in days}
    for path in sorted((REPO / "site/public/phrases").glob("*.html")):
        m = re.search(r'On (\d{4}-\d\d-\d\d), this exact phrase.*?</p>', path.read_text(encoding="utf-8"))
        if m:
            for party, total in re.findall(r"([DR]): \d+ of (\d+)", m.group(0)):
                if stale.get((m.group(1), party)) == int(total):
                    phrase_pages.append({"page": path.name, "peak_day": m.group(1), "party": party, "total": int(total)})
    report = {"command": "names_and_totals_party_totals.py", "repo_commit": git("rev-parse", "--short", "HEAD").strip(),
              "old_provenance": old["provenance"], "new_provenance": new["provenance"],
              "interval_semantics": new["interval_semantics"], "roster_changes": changes, "other_roster_rows_changed": other_changes,
              "days_where_the_two_rosters_differ": len(compared), "days_with_a_stale_total": days, "phrase_pages_printing_a_stale_total": phrase_pages}
    report["pages_printing_a_stale_total"] = [r["day"] for r in days if r["printed_times"]]
    report["phrase_pages"] = {"distinct": len({r["page"] for r in phrase_pages}),
                              **{p: sum(r["party"] == p for r in phrase_pages) for p in "DR"}}
    report["printed_shares"] = sum(r["printed_shares"] for r in days)
    report["shares_changed"] = sum(r["shares_whose_printed_decimal_changes"] for r in days)
    print(report["pages_printing_a_stale_total"], report["printed_shares"], report["shares_changed"])
    a.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for r in days:
        print(r)
    print("phrase pages", report["phrase_pages"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
