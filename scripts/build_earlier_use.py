"""Rebuild data/reference/earlier-use.json: which tracked phrases are in our releases from before 2025.

Run it on a machine that holds the older month files. GitHub Actions does not, so it only reads the result.

  python scripts/build_earlier_use.py --old <folder of YYYY-MM.jsonl files>            check new phrases only
  python scripts/build_earlier_use.py --old <folder> --all                             check every phrase again
  python scripts/build_earlier_use.py --status                                         how many are not checked

HOW NEW PHRASES GET CHECKED. A phrase that is not in the file is shown as not checked and names no first
office. Running this again fills it in; until then the site says less, never something untrue. A plain run
reuses the stored rows only when the older files and the method are the same as last time.

MATCHING is wider than the live counter's, on purpose. A use that the search misses makes a page call an old
phrase new. The live counter drops everything after "###", but many older releases put "###" at the top or
between two statements, so most of the text was never read. It also drops whole "Contact:" and
"For immediate release" lines, which in a release stored as one line is the whole release. Here:
  - only web addresses, mail addresses and phone numbers are removed, and each leaves a sentence break;
  - a phrase still has to sit inside one sentence, word for word;
  - hyphens read as spaces, and every kind of apostrophe reads as one;
  - reprints and releases with no party are read too: they are releases we hold.
One site's identical text on one date counts once, so a count is a minimum. Only a number and a date leave this
script, for phrases that are already public.

The phrases checked are the ones already in committed files: phrase pages, day tables and Daily Lines."""
from __future__ import annotations

import argparse
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import attribution, boilerplate, build, config, earlier_use, util  # noqa: E402


_REMOVED = [re.compile(r"\bhttps?://\S+", re.IGNORECASE), re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
            re.compile(r"\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}")]
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
_TOKEN = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)*")
_FOLD = str.maketrans({**dict.fromkeys("\u2018\u2019\u02bc\u00b4`", "'"), **dict.fromkeys("\u200b\u200c\u200d\u00ad\ufeff")})


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.translate(_FOLD).lower())


def fold(ngram: str) -> str:
    return " ".join(tokens(ngram))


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
    for pattern in _REMOVED:
        text = pattern.sub(boilerplate.STRIPPED, text)
    for sentence in _SENTENCE_SPLIT.split(text):
        toks = tokens(sentence)
        for n in sizes:
            for i in range(len(toks) - n + 1):
                gram = " ".join(toks[i:i + n])
                if gram in wanted:
                    found.add(gram)
    return found


def release_key(url: str, text: str, day: str) -> str:
    """One site's identical text on one date is one release, whatever address it was filed under."""
    return util.sha256_hex("\x00".join((attribution._host(url), day, " ".join(text.split()).lower())))


_WANTED: frozenset = frozenset()
_SIZES: tuple = ()


def _init(wanted):
    global _WANTED, _SIZES
    _WANTED = frozenset(wanted)
    _SIZES = tuple(sorted({len(g.split()) for g in _WANTED}))


def scan_month(path: str):
    """[(release key, date, url, phrases)] for every release we hold with an address, a text and a date."""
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
            rows.append((release_key(url, text, day), day, url, sorted(phrases_in(text, _WANTED, _SIZES))))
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
    kept = earlier_use.table(a.out)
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
        "note": ("Key: the phrase page id. Value: at least how many releases dated before 2025-01-01 carry the phrase, then "
                 "the earliest date we found. [0] means checked and none found. A phrase that is not here has not been "
                 "checked. The early years are thin, so a date is the earliest we found, never the first use. "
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
