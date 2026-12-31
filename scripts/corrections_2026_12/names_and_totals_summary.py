"""Correction 22, part 4: one row per published place that carried a wrong name, from parts 1 to 3.

  PY scripts/corrections_2026_12/names_and_totals_summary.py --out <json>
Unit: pages, and names printed on them. A row is wrong only when the evidence release's site is not listed for the name.
"""
import argparse
import collections
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
D = REPO / "docs/corrections-2026-12"
RIGHT = {"collins.senate.gov": "Susan M. Collins", "kennedy.house.gov": "Timothy M. Kennedy"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    one = json.loads((D / "names-wrong-member.json").read_text(encoding="utf-8"))
    chk = json.loads((D / "names-member-checks.json").read_text(encoding="utf-8"))
    ties = {(r["slug"], r["name"]): r["hosts_that_day"] for r in chk["names_on_phrase_pages"]}
    stored = {r["slug"]: r["host"] for c in chk["stored_phrase_records"].values() for r in c["first_use_rows"]}
    first, receipts, correct, unresolved = [], [], [], []
    for r in one["printed_names"]:
        slug = r["page"].split("/")[-1][:-5]
        if not r["page"].startswith("phrases/"):
            continue
        if r["kind"] == "receipt":
            hosts = [r["host"]]
        else:
            hosts = [r["host"]] if r.get("host") else ties.get((slug, r["name"])) or [h for h in [stored.get(slug)] if h]
        row = {"page": r["page"], "printed": r["name"], "kind": r["kind"], "evidence_hosts": hosts,
               "first_seen": r["first_seen"][:10], "last_seen": r["last_seen"][:10]}
        if len(hosts) != 1:
            unresolved.append(row)
        elif hosts[0] in RIGHT:
            (receipts if r["kind"] == "receipt" else first).append({**row, "right": RIGHT[hosts[0]]})
        else:
            correct.append(row)
    tied = [r for r in chk["day_rows_naming_a_tied_member"] if r["wrong"]]
    days = sorted({r["day"] for r in one["day_records"]["rows"]} | {r["day"] for r in tied})
    report = {"command": "names_and_totals_summary.py",
              "first_use_pages": len({r["page"] for r in first}), "first_use_by_name": collections.Counter(r["printed"] for r in first),
              "receipt_pages": len({r["page"] for r in receipts}), "receipts_by_name": collections.Counter(r["printed"] for r in receipts),
              "distinct_pages": len({r["page"] for r in first + receipts}),
              "last_day_any_wrong_name_on_a_phrase_page": max(r["last_seen"] for r in first + receipts),
              "day_rows_wrong_first": len(one["day_records"]["rows"]), "day_rows_wrong_tie": len(tied),
              "affected_days": days, "affected_days_count": len(days), "days_without_a_page": [d for d in days if not (REPO / f"site/public/day/{d}.html").exists()],
              "unresolved": unresolved, "first_use": first, "receipts": receipts, "names_that_were_right": correct}
    a.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print({k: v for k, v in report.items() if k not in ("first_use", "receipts", "names_that_were_right")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
