"""Correction 22, part 2: what the wrong labels did to the counts on phrase pages.

  PY scripts/corrections_2026_12/names_and_totals_party_effect.py --state <dl/state> --raw <congress-press 2025 on> --out <json>

Compares the committed phrase records of the last assembly before the fix (6eaa4a0a2) with the first after it
(770835624). Unit: one phrase page and one day. A change is counted only where a release that moved is dated that
day and holds the phrase, so later releases for other days do not enter. Phrases found with pipeline.phrases.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from pipeline import attribution as A, phrases, util  # noqa: E402

BEFORE, AFTER = "6eaa4a0a2", "770835624"


def tree(commit):
    names = subprocess.run(["git", "-C", str(REPO), "ls-tree", "-r", commit, "--", "data/derived/phrases"],
                           capture_output=True, encoding="utf-8", check=True).stdout.split("\n")
    rows = [n.split() for n in names if n.endswith(".json")]
    blob = subprocess.run(["git", "-C", str(REPO), "cat-file", "--batch"], input="\n".join(r[2] for r in rows).encode(),
                          capture_output=True, check=True).stdout
    out, at = {}, 0
    for r in rows:
        end = blob.index(b"\n", at)
        size = int(blob[at:end].split()[2])
        out[Path(r[3]).stem] = json.loads(blob[end + 1:end + 1 + size])
        at = end + 1 + size + 1
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True, type=Path)
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    wrong = {}
    for path in sorted(a.raw.glob("*.jsonl")):
        for line in path.open(encoding="utf-8"):
            rec = json.loads(line)
            m, day = rec.get("member") or {}, (rec.get("date") or "")[:10]
            bio = (m.get("bioguide_id") or "").strip() or None
            fix = A.correct(bio, rec.get("url"), day) if bio else None
            if fix and rec.get("text"):
                wrong[util.statement_id(rec["url"].strip(), rec["text"])] = (bio, fix["bioguide"])
    before, after = tree(BEFORE), tree(AFTER)
    both = set(before) & set(after)
    both = {s for s in both if before[s].get("ngram") and after[s].get("ngram")}
    by_gram = {before[s]["ngram"]: s for s in both}
    touched = collections.defaultdict(set)
    moved = collections.Counter()
    for line in gzip.open(a.state / "data/state/statements.jsonl.gz", "rt", encoding="utf-8"):
        r = json.loads(line)
        if r["id"] not in wrong:
            continue
        moved[wrong[r["id"]]] += 1
        if wrong[r["id"]][0] != "K000393":
            continue                      # Collins and Collins are one party: no party count moves
        for gram in {g for g, _n in phrases._doc_ngrams(r["text"], r, hold_person_spans=False)}:
            if gram in by_gram:
                touched[by_gram[gram]].add(r["published_at"])
    pages, days, peaks, direction = set(), 0, [], collections.Counter()
    other_peaks, by_page = [], collections.defaultdict(set)

    def peak_days(rec):
        return {p["day"] for p in rec["series"] if max(p.get(k, 0) for k in "DRI") == rec["peak_units"]}

    for slug, dates in touched.items():
        x, y = ({p["day"]: p for p in t[slug]["series"]} for t in (before, after))
        for day in dates:
            p, q = x.get(day, {}), y.get(day, {})
            d = tuple(q.get(k, 0) - p.get(k, 0) for k in "DR")
            if d != (0, 0):
                pages.add(slug)
                by_page[slug].add(day)
                days += 1
                direction[str(d)] += 1
        if slug in pages and before[slug]["peak_units"] != after[slug]["peak_units"]:
            row = [before[slug]["ngram"], before[slug]["peak_units"], after[slug]["peak_units"],
                   sorted(peak_days(before[slug])), sorted(peak_days(after[slug]))]
            # The label moved the peak only if the day that holds the higher peak is a day it changed.
            higher = max(before[slug], after[slug], key=lambda rec: rec["peak_units"])
            hit = by_page[slug] & peak_days(higher)
            (peaks if hit else other_peaks).append(row)
    # Control: how often the same two records differ on days with no moved release holding the phrase.
    control = collections.Counter()
    for slug in both:
        x, y = ({p["day"]: p for p in t[slug]["series"]} for t in (before, after))
        for day in x:
            if day not in touched.get(slug, ()):
                control["days"] += 1
                control["changed"] += any(x[day].get(k, 0) != y.get(day, {}).get(k, 0) for k in "DR")
                control["R_fell"] += y.get(day, {}).get("R", 0) < x[day].get("R", 0)
    strict = {s for s in pages for d in by_page[s]
              if {p["day"]: p for p in after[s]["series"]}.get(d, {}).get("R", 0)
              < {p["day"]: p for p in before[s]["series"]}.get(d, {}).get("R", 0)}
    first = [{"phrase": before[s]["ngram"], "slug": s, "before": before[s]["first_seen"].get("bioguide"),
              "after": after[s]["first_seen"].get("bioguide")} for s in sorted(both)
             if (before[s].get("first_seen") or {}).get("statement") in wrong
             and before[s]["first_seen"].get("bioguide") == wrong[before[s]["first_seen"]["statement"]][0]
             and before[s]["first_seen"].get("bioguide") != after[s]["first_seen"].get("bioguide")]
    report = {"command": "names_and_totals_party_effect.py", "before": BEFORE, "after": AFTER,
              "phrase_records_before": len(before), "phrase_records_after": len(after), "in_both": len(both),
              "releases_moved": {"/".join(k): v for k, v in moved.items()},
              "pages_with_a_changed_party_count": len(pages), "page_days_changed": days, "change_D_R": dict(direction),
              "pages_whose_peak_changed": len(peaks), "peaks": peaks, "peak_changed_for_another_reason": other_peaks,
              "pages_where_the_Republican_count_fell": len(strict), "control_untouched_page_days": dict(control), "first_office_changed": first}
    a.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("peaks",)}, ensure_ascii=False)[:5000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
