"""Replay input for the event alarm: normalize the public press-release mirror and hash its phrases.

  python scripts/alarm/extract.py RAW_DIR OUT_DIR LANE YYYY-MM [YYYY-MM ...]

RAW_DIR holds month files of github.com/dwillis/congress-press at one revision. LANE is `scraped` or
`propublica`; docs/12 Law L1 bars mixing them, so each is normalized and replayed on its own. The
production normalizer and the production phrase tokenizer do the work, so a phrase the live
instrument withholds (docs/06 Article XIII) is never counted here either.

Needs the privacy gate: PRIVACY_SALT, or the test suite's synthetic list (--synthetic-privacy). The
synthetic list cannot know the admitted names, so its output stays out of the repository.

One .npz per lane and month: for every eligible release, its day, party, office, source unit, first
collection time and the 64-bit hashes of its phrases. Phrase text is not written.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))


def gram_hash(gram: str) -> int:
    return int.from_bytes(hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest(), "little")


def months_around(month: str) -> list[str]:
    first = dt.date.fromisoformat(month + "-01")
    before = (first - dt.timedelta(days=1)).isoformat()[:7]
    after = (first + dt.timedelta(days=32)).isoformat()[:7]
    return [before, month, after]


def records(raw: Path, lane: str, month: str) -> list[dict]:
    """The month plus two days either side, so a joint release that crosses the edge stays one unit."""
    from pipeline.search import provenance
    first = dt.date.fromisoformat(month + "-01")
    low = (first - dt.timedelta(days=2)).isoformat()
    high = ((first + dt.timedelta(days=32)).replace(day=1) + dt.timedelta(days=2)).isoformat()
    out = []
    for name in months_around(month):
        path = raw / f"{name}.jsonl"
        if not path.is_file():
            continue
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                day = (row.get("date") or "")[:10]
                source = row.get("date_source")
                if low <= day < high and provenance.INSTRUMENTS.get(source) == lane:
                    out.append(row)
    return out


def arm_synthetic(directory: Path) -> None:
    import _suite
    os.environ["PRIVACY_TEST_SALT"] = _suite.SUITE_SALT
    from pipeline import privacy
    privacy.FORMS_PATH = _suite.write_form_list(directory)


def build_roster(raw: Path, lane: str, path: Path) -> None:
    """Every member who released anything in the lane, as production's own merge builds it."""
    from pipeline import roster
    from pipeline.search import provenance

    def rows():
        for name in sorted(raw.glob("*.jsonl")):
            with name.open(encoding="utf-8") as handle:
                for line in handle:
                    try:
                        row = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if provenance.INSTRUMENTS.get(row.get("date_source")) == lane:
                        yield row
    merged, _stats = roster.merge({}, rows())
    path.write_text(json.dumps(merged), encoding="utf-8")


def extract(raw: Path, out: Path, lane: str, month: str) -> str:
    target = out / lane / f"{month}.npz"
    if target.exists():
        return f"{lane} {month} kept"
    from pipeline import config, normalize, phrases, roster, util
    rows = normalize.normalize_records(records(raw, lane, month), run_id="alarm-replay",
                                       roster=roster.load())
    meta, hashes, offsets = [], [], [0]
    for row in rows:
        party = (row.get("member") or {}).get("party")
        if (row["published_at"][:7] != month or row.get("lane") != 1 or row.get("syndicated")
                or party not in config.COMPOSITE_PARTIES):
            continue
        grams = sorted(gram_hash(gram) for gram, _n in phrases._doc_ngrams(row.get("text", ""), row))
        hashes.extend(grams)
        offsets.append(len(hashes))
        meta.append([row["published_at"], party, (row["member"].get("bioguide") or row["id"]),
                     phrases._unit_key(row), row.get("observed_at"), row["id"]])
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    with partial.open("wb") as handle:
        np.savez(handle, hashes=np.array(hashes, dtype=np.uint64),
                 offsets=np.array(offsets, dtype=np.int64),
                 meta=np.array(json.dumps(meta)))
    partial.replace(target)
    return f"{lane} {month} releases={len(meta)} phrases={len(hashes)}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("lane", choices=("scraped", "propublica"))
    parser.add_argument("months", nargs="+")
    parser.add_argument("--synthetic-privacy", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        if args.synthetic_privacy:
            arm_synthetic(Path(scratch))
        from pipeline import roster
        roster_path = args.out / f"roster-{args.lane}.json"
        if not roster_path.exists():
            build_roster(args.raw, args.lane, roster_path)
        roster._CACHE = roster_path
        for month in args.months:
            print(extract(args.raw, args.out, args.lane, month), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
