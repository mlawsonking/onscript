"""docs/07 P14 step 3: diff an old and a new name index and measure the effect on what was published.

  PY scripts/nomenclature_refresh_diff.py --old <dir with the old tables> [--new data/reference/nomenclature]
      [--congress 119] [--since 2026-07-27] [--out report.json]

Reads bill-titles-<congress>.json, committee-names.json and verdicts-<congress>.json from both
directories, and the committed day records and post manifests under data/derived. Writes nothing
unless --out is given. Needs no privacy salt: it prints phrases that were already published on a
day page, and index names that are official bill and committee titles.

Estimators (unit, window, denominator):
  names      distinct indexed names per table; added and removed are set differences.
  verdicts   rows per table; "tagged" = ratio >= config.NOMENCLATURE_RATIO_MIN, the same test
             nomenclature.is_nomenclature applies. gained / lost = tagged in one table only.
  published  one item = one (day, party, surface, phrase), over committed day records from --since
             to --until. Surfaces:
               talking_point     every talking point the day record lists, eligible or not
               top_phrase        the "most synchronized phrase" the Daily Line states
               posted            a talking point or top phrase whose words are in a thread the post
                                 manifest records as posted
               top_synchronized  the day page's synchronized-phrase table
               party_column      sync_by_party rows
               duet, unison      dark surfaces (flags off); unison is the current awards.json only
             An item CHANGES when the old and new tables disagree about whether its phrase is an
             official name. Day records are never rewritten; this measures what a fresh assembly
             would have classed differently.

Calibrated on the 2026-11-23 refresh (tests/test_nomenclature_refresh_diff.py).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from pipeline import config, util  # noqa: E402


def _load(directory: Path, name: str) -> dict:
    path = directory / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _norm(phrase: str) -> str:
    return " ".join((phrase or "").split())


def tagged(table: dict) -> dict[str, dict]:
    floor = config.NOMENCLATURE_RATIO_MIN
    return {k: v for k, v in (table.get("verdicts") or {}).items() if v["ratio"] >= floor}


def diff_tables(old: Path, new: Path, congress: int) -> dict:
    out: dict = {}
    for label, name in (("bill_titles", f"bill-titles-{congress}.json"),
                        ("committee_names", "committee-names.json")):
        a, b = _load(old, name), _load(new, name)
        an, bn = set(a.get("names") or {}), set(b.get("names") or {})
        out[label] = {"old": len(an), "new": len(bn), "added": sorted(bn - an),
                      "removed": sorted(an - bn),
                      "old_fetch_date": a.get("fetch_date"), "new_fetch_date": b.get("fetch_date"),
                      "old_bills_parsed": a.get("bills_parsed"), "new_bills_parsed": b.get("bills_parsed")}
    a, b = _load(old, f"verdicts-{congress}.json"), _load(new, f"verdicts-{congress}.json")
    av, bv = a.get("verdicts") or {}, b.get("verdicts") or {}
    at, bt = tagged(a), tagged(b)
    lost = sorted(set(at) - set(bt))
    out["verdicts"] = {
        "old_index_version": a.get("index_version"), "new_index_version": b.get("index_version"),
        "old_counts": a.get("counts"), "new_counts": b.get("counts"),
        "ratio_min": config.NOMENCLATURE_RATIO_MIN,
        "rows_old": len(av), "rows_new": len(bv),
        "rows_added": len(set(bv) - set(av)), "rows_removed": len(set(av) - set(bv)),
        "tagged_old": len(at), "tagged_new": len(bt),
        "gained": sorted(set(bt) - set(at)),
        "lost": lost,
        "lost_no_longer_measured": sorted(k for k in lost if k not in bv),
        "lost_below_ratio": sorted(k for k in lost if k in bv),
    }
    return out


def _fold(text: str) -> str:
    """Case, spacing and apostrophe typography folded, for finding a phrase in printed prose."""
    return _norm(text).casefold().replace("\u2019", "'").replace("\u2018", "'")


def published_items(since: str, until: str = "9999-12-31"):
    """Yield (day, party, surface, phrase) for every published selection in [since, until]."""
    for path in sorted((config.DERIVED / "days").glob("*.json")):
        day = path.stem
        if not since <= day <= until:
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        manifest = _load(config.DERIVED / "manifest", f"post-{day}.json")
        threads = {r.get("party"): _fold(" ".join(map(str, r.get("thread") or [])))
                   for r in manifest.get("results") or [] if r.get("posted")}
        lines = record.get("daily_lines") or {}
        points = record.get("talking_points") or {}
        for party in sorted(set(lines) | set(points)):
            labels = [_norm(p.get("label")) for p in points.get(party) or []]
            for phrase in labels:
                yield day, party, "talking_point", phrase
            top = _norm((((lines.get(party) or {}).get("stats") or {}).get("top_phrase") or {}).get("text"))
            if top:
                yield day, party, "top_phrase", top
            for phrase in sorted({*labels, top} - {""}):
                if _fold(phrase) in threads.get(party, ""):
                    yield day, party, "posted", phrase
        for row in record.get("top_synchronized") or []:
            yield day, str(row.get("party")), "top_synchronized", _norm(row.get("ngram"))
        for party, rows in (record.get("sync_by_party") or {}).items():
            for row in rows or []:
                yield day, party, "party_column", _norm(row.get("ngram"))
        for row in record.get("duets") or []:
            yield day, "both", "duet", _norm(row.get("ngram"))
    for party, rows in (_load(config.DERIVED, "awards.json").get("unison") or {}).items():
        for row in rows or []:
            if since <= str(row.get("day")) <= until:
                yield str(row.get("day")), party, "unison", _norm(row.get("ngram"))


def _judging(directory: Path, congress: int) -> dict:
    """The verdicts table that judges `congress` in this directory: its own, else the highest one below
    it, which is what the live gate does for a newly seated Congress (nomenclature.judging_congress)."""
    for number in range(congress, config.NOMENCLATURE_INDEX_CONGRESS_MIN - 1, -1):
        table = _load(directory, f"verdicts-{number}.json")
        if table:
            return table
    return {}


def measure(old: Path, new: Path, congress: int, since: str,
            until: str = "9999-12-31") -> dict:
    """Which published selections of THIS Congress's days change class. Days of another Congress are
    judged by that Congress's table, so they are not this table's to change."""
    old_tagged = tagged(_judging(old, congress))
    new_tagged = tagged(_judging(new, congress))
    total = Counter()
    changes = []
    for day, party, surface, phrase in published_items(since, until):
        if util.congress_for_date(day) != congress:
            continue
        total[surface] += 1
        was, now = phrase in old_tagged, phrase in new_tagged
        if was != now:
            row = (new_tagged if now else old_tagged)[phrase]
            changes.append({"day": day, "party": party, "surface": surface, "phrase": phrase,
                            "change": "becomes_official_name" if now else "loses_official_name",
                            "cite": row.get("cite"), "ratio": row.get("ratio")})
    by = Counter((c["surface"], c["change"], c["party"]) for c in changes)
    by_month = Counter((c["surface"], c["change"], c["day"][:7]) for c in changes)
    selection_days = sorted({c["day"] for c in changes if c["surface"] in ("talking_point", "top_phrase", "posted")})
    return {
        "since": since, "until": until, "items_by_surface": dict(total),
        "changes": changes,
        "by_surface_change_party": {" | ".join(k): v for k, v in sorted(by.items())},
        "by_surface_change_month": {" | ".join(k): v for k, v in sorted(by_month.items())},
        "top_phrases": Counter(c["phrase"] for c in changes).most_common(10),
        "affected_days_daily_line_or_post": selection_days,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--old", required=True, type=Path)
    ap.add_argument("--new", type=Path, default=config.REFERENCE / "nomenclature")
    ap.add_argument("--congress", type=int, default=119)
    ap.add_argument("--since", default="2026-07-27")
    ap.add_argument("--until", default="9999-12-31")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    report = {"tables": diff_tables(args.old, args.new, args.congress),
              "published": measure(args.old, args.new, args.congress, args.since, args.until)}
    if args.out:
        args.out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    t, p = report["tables"], report["published"]
    for label in ("bill_titles", "committee_names"):
        row = t[label]
        print(f"{label}: {row['old']} -> {row['new']} names (+{len(row['added'])}, -{len(row['removed'])}); "
              f"fetched {row['old_fetch_date']} -> {row['new_fetch_date']}")
    v = t["verdicts"]
    print(f"verdicts: rows {v['rows_old']} -> {v['rows_new']}; tagged at {v['ratio_min']}: "
          f"{v['tagged_old']} -> {v['tagged_new']} (gained {len(v['gained'])}, lost {len(v['lost'])}: "
          f"{len(v['lost_no_longer_measured'])} no longer measured, {len(v['lost_below_ratio'])} below the ratio)")
    print(f"published items since {p['since']}: {p['items_by_surface']}")
    print(f"items whose class changes: {len(p['changes'])}")
    for key, n in p["by_surface_change_party"].items():
        print(f"  {key}: {n}")
    print(f"days whose Daily Line or post carried a changed phrase: {p['affected_days_daily_line_or_post']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
