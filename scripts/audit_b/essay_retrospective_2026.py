"""Audit B: recompute the record-based figures of content/essays/retrospective-2026.json.

This essay is not about the 2001-2026 monthly files. Its stated source is the published day
records (data/derived/days/<day>.json, Lane 1 by construction), the assembly manifests and the
GitHub Actions run list. The monthly mirror cannot reproduce those counts (the essay itself
notes the mirror only grows after a day is assembled), so this script recomputes from the
committed day records, with its own code (no pipeline/ or scripts/ imports):
  statements  participation.<party>.measures.publication_participation.denominator
  offices     participation.<party>.measures.office_participation.denominator
  phrases     distinct ngrams in sync_by_party (both parties) over a window
  fingerprint instrument_fingerprint.sha256 prefix over the freeze window
GitHub run counts, readiness-replay baselines and phrase-evidence receipts are not recomputed
(run list and gate-time manifests are outside audit B's scope; phrase evidence belongs to
audit A); run_all.py marks them.

Run: C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/essay_retrospective_2026.py [--json OUT]
"""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DAYS = REPO / "data" / "derived" / "days"
OUT: dict[str, object] = {}


def put(key, value, note=""):
    OUT[key] = {"value": value, "note": note}
    print(f"{key}\t{value}\t{note}")


def span(a, b):
    d = date.fromisoformat(a)
    while d <= date.fromisoformat(b):
        yield d.isoformat()
        d += timedelta(days=1)


def rec(day):
    p = DAYS / f"{day}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def measure(r, party, name):
    try:
        return r["participation"][party]["measures"][name]["denominator"]
    except (KeyError, TypeError):
        return None


def main(argv):
    freeze = list(span("2026-10-15", "2026-11-10"))
    recs = {d: rec(d) for d in freeze}
    present = [d for d, r in recs.items() if r]
    fps = {(r.get("instrument_fingerprint") or {}).get("sha256", "")[:8] for r in recs.values() if r}
    put("freeze.day_records", len(present))
    put("freeze.distinct_fingerprints", len(fps), ",".join(sorted(fps)))
    for a, b in (("2026-10-12", "2026-10-16"), ("2026-10-19", "2026-10-23"),
                 ("2026-10-26", "2026-10-30"), ("2026-11-02", "2026-11-06"),
                 ("2026-11-04", "2026-11-06")):
        for p in "DR":
            vals = [measure(rec(d), p, "publication_participation") for d in span(a, b)]
            put(f"stmts.{a}..{b}.{p}", sum(v or 0 for v in vals),
                "missing days: " + str(sum(1 for v in vals if v is None)))
    for d in ("2026-11-03", "2026-11-04"):
        r = rec(d)
        for p in "DR":
            put(f"stmts.{d}.{p}", measure(r, p, "publication_participation"))
            put(f"offices.{d}.{p}", measure(r, p, "office_participation"))
    for d in span("2026-11-04", "2026-11-06"):
        r = rec(d)
        for p in "DR":
            put(f"phrases_listed.{d}.{p}", len((r.get("sync_by_party") or {}).get(p) or []))
    ngrams = set()
    first_seen = []
    for d in span("2026-11-04", "2026-11-10"):
        r = rec(d) or {}
        for p in "DR":
            for ph in (r.get("sync_by_party") or {}).get(p) or []:
                ngrams.add(ph["ngram"])
                fs = (ph.get("first_seen") or {}).get("date")
                if fs:
                    first_seen.append(fs)
    put("phrases.2026-11-04..10.distinct", len(ngrams))
    put("phrases.2026-11-04..10.latest_first_seen", max(first_seen) if first_seen else None)
    put("phrases.2026-11-04..10.earliest_first_seen", min(first_seen) if first_seen else None)

    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps(OUT, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
