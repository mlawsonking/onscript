"""Sheets for the false-alarm reading, and the count of what the readers said.

  python scripts/alarm/readers.py sheets DATA RAW          # DATA/sheets.json: every alarm to be read
  python scripts/alarm/readers.py count DATA ONE TWO [THREE]     # the readers' answers, each {day: {"kind": ...}}

A sheet holds the day, the offices of each party that released, the alarm's words, and the headlines of twelve
releases (six a party, drawn with seed 20261223) that use one of them. Sheets quote releases, so they stay in DATA.
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "alarm"))

SEED = 20261223
SAMPLE = 60
KINDS = ("event", "action", "yearly", "nothing")
FALSE = ("yearly", "nothing")


def chosen(data: Path) -> list[dict]:
    live = json.loads((data / "score-scraped-test.json").read_text(encoding="utf-8"))["alarms"]
    other = json.loads((data / "score-propublica-test.json").read_text(encoding="utf-8"))["alarms"]
    if len(other) > SAMPLE:
        other = random.Random(SEED).sample(other, SAMPLE)
    return [{**row, "lane": "scraped"} for row in live] + [{**row, "lane": "propublica"} for row in other]


def sheets(data: Path, raw: Path) -> list[dict]:
    import extract
    from pipeline import normalize, roster
    out = []
    for row in chosen(data):
        words = [word["word"] for word in row["words"]]
        pattern = re.compile("|".join(rf"\b{re.escape(word)}\b" for word in words), re.IGNORECASE)
        titles: dict[str, list] = {"D": [], "R": []}
        roster._CACHE = data / f"roster-{row['lane']}.json"
        month = [release for release in extract.records(raw, row["lane"], row["day"][:7])
                 if release["date"][:10] == row["day"]]
        for release in normalize.normalize_records(month, run_id="readers", roster=roster.load()):
            party = release["member"]["party"]
            if party in titles and pattern.search(release["text"]):
                titles[party].append(" ".join((release.get("title") or "").split())[:160])
        draw = random.Random(SEED)
        out.append({"day": row["day"], "source": row["lane"],
                    "offices_released": {party: row["parties"][party]["offices"] for party in titles},
                    "words": words, "also_loud": [word["word"] for word in row["loud"]][:10],
                    "headlines": {party: draw.sample(sorted(set(found)), min(6, len(set(found))))
                                  for party, found in titles.items()}})
    return out


def count(data: Path, paths: list[Path]) -> dict:
    from score import wilson
    readers = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    out, splits = {}, []
    for row in chosen(data):
        kinds = [reader[row["day"]]["kind"] for reader in readers if row["day"] in reader]
        assert all(kind in KINDS for kind in kinds), kinds
        agreed = next((kind for kind in KINDS if kinds.count(kind) >= 2), None)
        if kinds[0] != kinds[1]:
            splits.append(row["day"])
        total = out.setdefault(row["lane"], {"alarms": 0, "unsettled": [], **dict.fromkeys(KINDS, 0)})
        total["alarms"] += 1
        if agreed:
            total[agreed] += 1
        else:
            total["unsettled"].append(row["day"])
    for total in out.values():
        wrong = sum(total[kind] for kind in FALSE)
        total["false"] = wrong
        total["share"], total["interval"] = round(wrong / total["alarms"], 3), wilson(wrong, total["alarms"])
    return {"splits": splits, "sources": out}


def main() -> int:
    data = Path(sys.argv[2])
    if sys.argv[1] == "sheets":
        rows = sheets(data, Path(sys.argv[3]))
        (data / "sheets.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{len(rows)} sheets")
    else:
        print(json.dumps(count(data, [Path(name) for name in sys.argv[3:]]), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
