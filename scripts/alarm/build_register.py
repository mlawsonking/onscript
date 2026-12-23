"""Merge the collected lists into evaluation/alarm/register.json.

  python scripts/alarm/build_register.py LISTS_DIR

LISTS_DIR holds ap_flags.json, google_shocks.json, yearly.json and scheduled.json as collected on
2026-12-23 under evaluation/alarm/REGISTER-RULES.md. Rows about one event are joined when they are at
most a day apart and share a distinctive term. CORE names the core events by the rules in that file.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evaluation" / "alarm" / "register.json"
GENERIC = set("""gun violence|mass shooting|terrorist attack|supreme court|hurricane|school shooting|shooting|flooding
|firefighters|wildfire|background check|texas|california|florida|isis|isil|first responders|police shooting|taliban|iraq
|syria|domestic terrorism|assault weapons|fema|louisiana""".replace("\n", "").split("|"))
# date, or date|word in the title when a day holds two events -> test letter
CORE = {
    "2013-06-26": "C",
    "2013-09-16": "A",
    "2013-10-01": "E",
    "2014-07-07": "B",
    "2014-07-17|Malaysia": "B",
    "2014-08-08|First": "B",
    "2014-09-22": "B",
    "2015-06-26": "C",
    "2015-09-25": "D",
    "2015-11-13|Attacks": "B",
    "2015-11-13|First": "B",
    "2015-12-02": "A",
    "2015-12-26": "F",
    "2016-01-21": "F",
    "2016-02-13": "D",
    "2016-06-12": "A",
    "2017-04-06": "B",
    "2017-05-09": "D",
    "2017-06-14": "A",
    "2017-08-25": "F",
    "2017-09-10": "F",
    "2017-09-20": "F",
    "2017-10-02": "A",
    "2017-11-05": "A",
    "2018-01-20": "E",
    "2018-02-14": "A",
    "2018-05-18": "A",
    "2018-09-14": "F",
    "2018-10-10": "F",
    "2018-10-27": "A",
    "2018-11-07": "D",
    "2018-11-08|Wildfires": "F",
    "2018-11-08|Shooting": "A",
    "2018-11-30": "D",
    "2018-12-22": "E",
    "2019-05-31": "A",
    "2019-08-03": "A",
    "2019-12-18": "D",
    "2020-01-02": "B",
    "2020-03-13": "F",
    "2020-09-18": "D",
    "2021-01-06": "A",
    "2021-01-13": "D",
    "2021-02-13": "F",
    "2021-03-22": "A",
    "2021-04-02": "A",
    "2021-06-24": "A",
    "2021-06-25": "F",
    "2021-08-26": "B",
    "2021-08-29": "F",
    "2021-12-10": "F",
    "2022-02-23": "B",
    "2022-03-16": "B",
    "2022-05-14": "A",
    "2022-05-24": "A",
    "2022-06-24": "C",
    "2022-06-27": "A",
    "2022-09-28": "F",
    "2022-12-21": "F",
    "2023-01-22": "A",
    "2023-03-30": "D",
    "2023-08-08": "F",
    "2023-10-03": "D",
    "2023-10-06": "B",
    "2023-10-25": "A",
    "2024-01-11": "B",
    "2024-01-13": "F",
    "2024-05-30": "D",
    "2024-07-13": "A",
    "2024-09-26": "F",
    "2024-12-29": "D",
    "2025-01-01": "A",
    "2025-01-29": "A",
    "2025-06-12": "B",
    "2025-06-21": "B",
    "2025-07-04|Floods": "F",
    "2025-10-01": "E",
    "2025-12-25": "B",
    "2026-01-03": "B",
    "2026-01-23|Winter": "F",
    "2026-01-31": "E",
    "2026-02-14": "E",
    "2026-02-28": "B",
    "2026-03-06": "B",
    "2026-04-02": "D",
    "2026-04-25": "A",
    "2026-06-28": "F",
}


def merge(rows: list[dict]) -> list[dict]:
    day = dt.date.fromisoformat
    events: list[dict] = []
    for row in sorted((r for r in rows if r["kept"]), key=lambda r: (r["date"], r["list"])):
        for event in events:
            near = abs((day(event["date"]) - day(row["date"])).days) <= 1
            if near and (set(event["terms"]) & set(row["terms"])) - GENERIC:
                event["lists"] = sorted(set(event["lists"]) | {row["list"]})
                event["terms"] += [term for term in row["terms"] if term not in event["terms"]]
                event["large"] = event["large"] or row["large"]
                event["titles"].append(row["title"])
                break
        else:
            events.append({"date": row["date"], "title": row["title"], "titles": [row["title"]],
                           "large": row["large"], "fact": row.get("large_fact", ""),
                           "lists": [row["list"]], "terms": list(row["terms"]), "core": ""})
    used = set()
    for event in events:
        for key, letter in CORE.items():
            date, _, word = key.partition("|")
            if event["date"] == date and (not word or any(word in t for t in event["titles"])):
                event["core"] = letter
                used.add(key)
        event.pop("titles")
    if used != set(CORE):
        raise SystemExit(f"no event for {sorted(set(CORE) - used)}")
    return events


def main() -> int:
    source = Path(sys.argv[1])
    read = lambda name: json.loads((source / f"{name}.json").read_text(encoding="utf-8"))
    rows = read("ap_flags") + read("google_shocks") + read("yearly")
    events = merge(rows)
    left_out = [{"list": r["list"], "year": r["year"], "title": r["title"], "reason": r["reason_left_out"]}
                for r in rows if not r["kept"]]
    dates = sorted(read("scheduled"), key=lambda r: (r["date"], r["name"]))
    payload = {"schema_version": 1, "collected": "2026-12-23", "events": events,
               "scheduled": dates, "left_out": left_out}
    OUT.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(events)} events, {sum(bool(e['core']) for e in events)} core, {len(dates)} fixed dates, "
          f"{len(left_out)} left out")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
