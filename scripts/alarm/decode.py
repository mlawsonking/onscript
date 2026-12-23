"""Turn phrase hashes from a replay back into words, by reading the releases of the days asked for.

Used by score.py. Output holds phrase text that the real privacy list has not screened, so it stays in
DATA_DIR and out of the repository.
"""
from __future__ import annotations

import json
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "alarm"))

import extract  # noqa: E402

_STATE: dict = {}


def _start(roster_path: str) -> None:
    _STATE["scratch"] = tempfile.TemporaryDirectory()
    extract.arm_synthetic(Path(_STATE["scratch"].name))
    from pipeline import roster
    roster._CACHE = Path(roster_path)


def _one(job) -> dict[int, str]:
    raw, lane, month, wanted = job
    from pipeline import alarm
    from pipeline.search import provenance
    out: dict[int, str] = {}
    with (Path(raw) / f"{month}.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            need = wanted.get((row.get("date") or "")[:10])
            if not need or provenance.INSTRUMENTS.get(row.get("date_source")) != lane:
                continue
            if need <= out.keys():
                continue
            member = row.get("member") or {}
            bio = (member.get("bioguide_id") or member.get("bioguide") or "").strip() or None
            for gram in alarm.words_of({"text": row.get("text") or "", "member": {"bioguide": bio}}):
                value = extract.gram_hash(gram)
                if value in need:
                    out[value] = gram
    return out


def decode(raw: Path, data: Path, lane: str, wanted: dict[str, set[int]], workers: int = 4) -> dict[int, str]:
    """{hash: words} for `wanted`, a map of day to the hashes seen that day."""
    cache = data / f"words-{lane}.json"
    words = {int(k): v for k, v in json.loads(cache.read_text(encoding="utf-8")).items()} if cache.exists() else {}
    by_month: dict[str, dict] = defaultdict(dict)
    for day, hashes in wanted.items():
        left = set(hashes) - words.keys()
        if left:
            by_month[day[:7]][day] = left
    jobs = [(str(raw), lane, month, days) for month, days in sorted(by_month.items())]
    if jobs:
        with ProcessPoolExecutor(workers, initializer=_start,
                                 initargs=(str(data / f"roster-{lane}.json"),)) as pool:
            for found in pool.map(_one, jobs):
                words.update(found)
        cache.write_text(json.dumps({str(k): v for k, v in words.items()}), encoding="utf-8")
    return words
