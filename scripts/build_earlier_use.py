"""Rebuild data/reference/earlier-use.json: which tracked phrases are in our releases from before 2025.

Run it on a machine that holds the older month files. GitHub Actions does not, so it only reads the result.

  python scripts/build_earlier_use.py --old <folder of YYYY-MM.jsonl files>            check new phrases only
  python scripts/build_earlier_use.py --old <folder> --all                             check every phrase again
  python scripts/build_earlier_use.py --status                                         how many are not checked

HOW NEW PHRASES GET CHECKED. A phrase that is not in the file is shown as not checked and names no first
office. Running this again fills it in; until then the site says less, never something untrue. A plain run
reuses the stored rows only when the older files and the method are the same as last time.

MATCHING is the live counter's own: the same strip, sentence split and tokens (pipeline/boilerplate.py), the
same exclusions (syndicated reprints, no party), one count per release. Straight and curly apostrophes are
read as one, as claims and office counts do. Possible private names are not held here, as in
phrases.attach_offices: only a number and a date leave this script, for phrases that are already public.

The phrases checked are the ones already in committed files: phrase pages, day tables and Daily Lines."""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import boilerplate, build, config, earlier_use, normalize, util  # noqa: E402


def fold(ngram: str) -> str:
    return " ".join(boilerplate.fold_token(t) for t in ngram.split())


def tracked_phrases(derived: Path) -> set[str]:
    """Every phrase a committed public record carries. A masked label is not a phrase."""
    out: set[str] = set()
    for path in sorted((derived / "phrases").glob("*.json")):
        if path.stem != "top":
            out.add((util.read_json(path, {}) or {}).get("ngram") or "")
    top = util.read_json(derived / "phrases" / "top.json", {}) or {}
    rows = list(top.get("by_peak") or []) + list(top.get("by_velocity") or [])
    for path in sorted((derived / "days").glob("*.json")):
        day = util.read_json(path, {}) or {}
        rows += day.get("top_synchronized") or []
        for own in (day.get("sync_by_party") or {}).values():
            rows += own or []
        for line in (day.get("daily_lines") or {}).values():
            out.add((((line or {}).get("stats") or {}).get("top_phrase") or {}).get("text") or "")
    out |= {(row or {}).get("ngram") or "" for row in rows}
    return {p for p in out if p and "[" not in p}


def phrases_in(text: str, wanted: frozenset, sizes: tuple) -> set[str]:
    found = set()
    for toks in boilerplate.sentences(text):
        toks = [boilerplate.fold_token(t) for t in toks]
        for n in sizes:
            for i in range(len(toks) - n + 1):
                gram = " ".join(toks[i:i + n])
                if gram in wanted:
                    found.add(gram)
    return found


_WANTED: frozenset = frozenset()
_SIZES: tuple = ()


def _init(wanted):
    global _WANTED, _SIZES
    _WANTED = frozenset(wanted)
    _SIZES = tuple(sorted({len(g.split()) for g in _WANTED}))


def scan_month(path: str):
    """[(statement id, date, url, phrases)] for every release the live counter would have counted."""
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            url, text, day = (rec.get("url") or "").strip(), rec.get("text") or "", (rec.get("date") or "")[:10]
            if not url or not text.strip() or len(day) != 10 or day >= earlier_use.BEFORE:
                continue
            if normalize._party((rec.get("member") or {}).get("party")) not in config.ALL_PARTIES:
                continue
            if normalize.is_syndicated(text):
                continue
            rows.append((util.statement_id(url, text), day, url, sorted(phrases_in(text, _WANTED, _SIZES))))
    return rows


def scan(files, wanted, jobs):
    seen, first, last, found = set(), None, None, {}
    with ProcessPoolExecutor(jobs, initializer=_init, initargs=(sorted(wanted),)) as pool:
        for rows in pool.map(scan_month, [str(f) for f in files]):
            for sid, day, url, grams in rows:
                if sid in seen:
                    continue
                seen.add(sid)
                first, last = min(first or day, day), max(last or day, day)
                for gram in grams:
                    row = found.setdefault(gram, [0, day, url])
                    row[0] += 1
                    if (day, url) < (row[1], row[2]):
                        row[1], row[2] = day, url
    return {"releases": len(seen), "first_date": first, "last_date": last}, found


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--old", type=Path)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--out", type=Path, default=earlier_use.PATH)
    ap.add_argument("--detail", type=Path, help="also write each phrase with its earliest address, for checking by hand")
    a = ap.parse_args(argv)
    tracked = tracked_phrases(config.DERIVED)
    kept = (util.read_json(a.out, {}) if a.out.exists() else {}) or {}
    rows = dict(kept.get("phrases") or {})
    todo = {p for p in tracked if a.all or build.phrase_slug(p) not in rows}
    if a.status or not a.old:
        print(f"{len(tracked)} tracked phrases, {len(todo)} not checked")
        return 0
    files = sorted(f for f in a.old.glob("????-??.jsonl") if f.stem < earlier_use.BEFORE[:7])
    if not files:
        raise SystemExit("no month files before 2025 in that folder")
    source = {"month_files": len(files), "bytes": sum(f.stat().st_size for f in files)}
    same = (kept.get("method_version") == earlier_use.METHOD_VERSION
            and {k: (kept.get("source") or {}).get(k) for k in source} == source)
    if not a.all and rows and not same:
        raise SystemExit("the older files or the method changed since the last run: use --all")
    corpus, found = scan(files, {fold(p) for p in todo}, a.jobs)
    if a.all:
        rows = {}
    for phrase in todo:
        hit = found.get(fold(phrase))
        rows[build.phrase_slug(phrase)] = [hit[0], hit[1]] if hit else [0]
    head = {
        "schema_version": 1, "method_version": earlier_use.METHOD_VERSION, "before": earlier_use.BEFORE,
        "note": ("Key: the phrase page id. Value: how many releases dated before 2025-01-01 carry the phrase, then "
                 "the earliest date among them. [0] means checked and none found. A phrase that is not here has not been "
                 "checked. The early years are thin, so a date is the earliest we hold, never the first use. "
                 "Rebuild: scripts/build_earlier_use.py."),
        "source": {**source, **corpus},
    }
    body = ",\n".join(f"  {json.dumps(k)}: {json.dumps(rows[k])}" for k in sorted(rows))
    text = json.dumps(head, indent=1)[:-2] + ',\n "phrases": {\n' + body + "\n }\n}\n"
    json.loads(text)
    a.out.write_text(text, encoding="utf-8", newline="\n")
    if a.detail:
        a.detail.write_text(json.dumps({p: found.get(fold(p)) for p in sorted(todo)}, ensure_ascii=False, indent=0),
                            encoding="utf-8")
    print(f"{len(todo)} checked against {corpus['releases']:,} releases; "
          f"{sum(1 for p in todo if fold(p) in found)} have earlier use; {len(rows)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
