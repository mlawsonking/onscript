# Audit 2026-12-22 job A. AUDIT_A_STATE = folder holding statements.jsonl.gz, extractions.jsonl and
# ledger.json from an extracted data-latest state.tar.gz. See docs/audit-2026-12-22/HANDOFF-A.md.
"""Replay every published day's claims under the old (published) and new (audit A) count rules.

usage: python replay.py REPO OUT_JSON
REPO must be the branch checkout (new pipeline code). Reads committed day records and manifests from
REPO/data/derived, statements and the extraction cache from the 2026-12-21 data-latest release extract.

For each published claim (label already admitted by the privacy gate when it was published):
  * support set = the party's lane-1 statements for the day, observed at or before the day's assemble
    manifest generated_at, whose FULL text carries the label (boilerplate.contains_gram, apostrophe-folded)
  * fragments = the cached extraction fragments of those statements (the receipt pool)
  * new verdict = verify.verify_talking_point(require_contract=True) on contracts.canonical_claim, then
    run_assemble._citations must bind 3 receipts from 3 different offices
New claims the new rule might DISCOVER are not replayed: candidate admission needs the CI-only salt.
"""
import os, gzip, json, sys, glob, os
from collections import defaultdict

REPO, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, REPO)
sys.stdout.reconfigure(encoding="utf-8")
from pipeline import boilerplate, contracts, verify, roster, run_assemble  # noqa: E402

STATE = os.environ["AUDIT_A_STATE"]
stmts = [json.loads(l) for l in gzip.open(f"{STATE}/statements.jsonl.gz", "rt", encoding="utf-8")]
by_id = {s["id"]: s for s in stmts}
by_day_party = defaultdict(list)
for s in stmts:
    if s.get("lane") == 1:
        by_day_party[(s["published_at"], (s.get("member") or {}).get("party"))].append(s)
ext = {}
for l in open(f"{STATE}/extractions.jsonl", encoding="utf-8"):
    r = json.loads(l); ext[r["id"]] = r.get("fragments") or []
rmap = roster.load(allow_build=False)

rows = []
for path in sorted(glob.glob(f"{REPO}/data/derived/days/*.json")):
    day = os.path.basename(path)[:-5]
    rec = json.load(open(path, encoding="utf-8"))
    mpath = f"{REPO}/data/derived/manifest/assemble-{day}.json"
    man = json.load(open(mpath, encoding="utf-8")) if os.path.exists(mpath) else {}
    cut = man.get("generated_at") or "9999"
    for party, tps in (rec.get("talking_points") or {}).items():
        line = ((rec.get("daily_lines") or {}).get(party) or {}).get("composite") or ""
        pool = [s for s in by_day_party[(day, party)] if (s.get("observed_at") or "") <= cut]
        for tp in tps or []:
            label = tp.get("label") or ""
            support = [s for s in pool if boilerplate.contains_gram(s.get("text", ""), label)]
            offices = {(s.get("member") or {}).get("bioguide") for s in support} - {None}
            units = {s.get("joint_group") or (s.get("member") or {}).get("bioguide") for s in support} - {None}
            fams = {(s.get("document_family") or {}).get("family_id") or s.get("joint_group") or s["id"]
                    for s in support}
            new_tp = {"id": tp.get("id"), "party": party, "day": day, "label": label,
                      "member_count": len(offices), "statements": sorted(s["id"] for s in support),
                      "fragments": [{"text": f["text"], "statement": s["id"]}
                                    for s in support for f in ext.get(s["id"], [])
                                    if boilerplate.contains_gram(f["text"], label)],
                      "topics": tp.get("topics") or []}
            try:
                claim = contracts.canonical_claim(new_tp, by_id)
                ok, reasons = verify.verify_talking_point(claim, by_id, require_contract=True)
            except (TypeError, ValueError) as e:
                claim, ok, reasons = new_tp, False, [f"contract:{e}"]
            cites = run_assemble._citations(claim, by_id, rmap) if ok else []
            cite_offices = {c.get("office_id") for c in cites}
            if ok and len(cites) < 3:
                ok, reasons = False, ["receipt-binding: fewer than 3 receipts from 3 offices"]
            old_offices = set(tp.get("office_ids") or [])
            old_cite_offices = {c.get("office_id") for c in tp.get("citations") or []}
            rows.append({
                "day": day, "party": party, "label": label, "claim_id": tp.get("claim_id") or tp.get("id"),
                "printed_in_line": f'"{tp.get("display_quote") or label}"'.lower() in line.lower()
                                   or (tp.get("display_quote") or "").lower() in line.lower(),
                "old": {"member_count": tp.get("member_count"), "counts": tp.get("counts"),
                        "offices": len(old_offices), "receipt_offices": len(old_cite_offices)},
                "new": {"offices": len(offices), "units": len(units), "releases": len(support),
                        "families": len(fams), "publish": ok,
                        "reasons": [r for r in reasons if not r.startswith("support-count")] if not ok else [],
                        "receipt_offices": len(cite_offices)},
                "statements_after_cut_excluded": sum(
                    1 for s in by_day_party[(day, party)]
                    if (s.get("observed_at") or "") > cut and boilerplate.contains_gram(s.get("text", ""), label)),
            })

json.dump(rows, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
days = {r["day"] for r in rows}
changed = [r for r in rows if r["new"]["offices"] != r["old"]["member_count"]]
refused = [r for r in rows if not r["new"]["publish"]]
old_two_office = [r for r in rows if r["old"]["offices"] < 3 or r["old"]["receipt_offices"] < 3]
print(f"published days with claims: {len(days)}; published claims: {len(rows)}")
print(f"claims whose printed count changes: {len(changed)} on {len({r['day'] for r in changed})} days "
      f"(up {sum(1 for r in changed if r['new']['offices'] > (r['old']['member_count'] or 0))}, "
      f"down {sum(1 for r in changed if r['new']['offices'] < (r['old']['member_count'] or 0))})")
print(f"claims printed in a daily line whose count changes: {sum(1 for r in changed if r['printed_in_line'])}")
print(f"claims published with <3 offices or <3 receipt offices under the old rule: {len(old_two_office)}")
print(f"claims the new rule refuses: {len(refused)}")
for r in refused:
    print(f"  REFUSED {r['day']} {r['party']} {r['label']!r}: old printed {r['old']['member_count']} "
          f"(offices {r['old']['offices']}, receipt offices {r['old']['receipt_offices']}); new offices "
          f"{r['new']['offices']} units {r['new']['units']} releases {r['new']['releases']}; {r['new']['reasons']}")
for d in ("2026-07-27", "2026-10-15", "2026-11-20", "2026-12-17", "2026-12-11"):
    for r in rows:
        if r["day"] == d:
            print(f"  {d} {r['party']} {r['label']!r}: old {r['old']['member_count']} -> new offices "
                  f"{r['new']['offices']} units {r['new']['units']} releases {r['new']['releases']} families "
                  f"{r['new']['families']} publish={r['new']['publish']} {r['new']['reasons']}")
