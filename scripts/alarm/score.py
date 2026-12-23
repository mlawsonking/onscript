"""Score one replay against evaluation/alarm/register.json and the pass marks.

  python scripts/alarm/score.py DATA_DIR RAW_DIR LANE PERIOD

PERIOD is `tune` or `test`. Writes DATA_DIR/score-LANE-PERIOD.json (words included, private: the replay ran
without the real privacy list) and prints counts only. False alarms are read by people or models, not here;
readers.py prepares their sheets.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "alarm"))

import decode  # noqa: E402
import replay  # noqa: E402
from pipeline import alarm, config  # noqa: E402
from pipeline.search import provenance  # noqa: E402

WINDOW = 4                       # the event's day and the three after
DRAWS = 200
SEED = 20261223
MOVED_SHARE, MOVED_RATIO = 0.25, 2.0


def wilson(hits: int, total: int) -> list[float] | None:
    if not total:
        return None
    z, share = 1.959964, hits / total
    middle = share + z * z / (2 * total)
    spread = z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total))
    return [round((middle - spread) / (1 + z * z / total), 3), round((middle + spread) / (1 + z * z / total), 3)]


def pattern(terms: list[str]) -> re.Pattern:
    terms = [re.escape(alarm._plain(term.replace("\u2019", "'"))) for term in terms]
    return re.compile("|".join(rf"(?<![a-z0-9]){term}(?![a-z0-9])" for term in terms))


def caught(date: str, terms: re.Pattern, words: dict[str, list[str]], window: int = WINDOW) -> dict | None:
    for after in range(window):
        day = alarm.shift(date, after)
        match = [word for word in words.get(day, ()) if terms.search(word)]
        if match:
            return {"day": day, "days_after": after, "words": match}
    return None


def offices_naming(raw: Path, lane: str, events: list[dict]) -> dict:
    """The offices of each party whose releases used each term of each event, by day."""
    jobs = defaultdict(list)
    for index, event in enumerate(events):
        terms = [(term, pattern([term])) for term in event["terms"]]
        for offset in range(-alarm.BEFORE_DAYS, WINDOW):
            jobs[alarm.shift(event["date"], offset)].append((index, terms))
    out = defaultdict(set)
    for month in sorted({day[:7] for day in jobs}):
        path = raw / f"{month}.jsonl"
        if not path.is_file():
            continue
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                row = json.loads(line)
                day = (row.get("date") or "")[:10]
                if day not in jobs or provenance.INSTRUMENTS.get(row.get("date_source")) != lane:
                    continue
                member = row.get("member") or {}
                party = config.PARTY_NORMALIZE.get((member.get("party") or "").strip().lower())
                text = (row.get("text") or "").lower().replace("\u2019", "'")
                for index, terms in jobs[day]:
                    for term, found in terms:
                        if found.search(text):
                            out[index, term, party, day].add(member.get("bioguide_id") or member.get("bioguide"))
    return out


def wrote_about(index: int, event: dict, naming: dict, offices: alarm.Offices) -> dict:
    """The term each party jumped on, and whether one term jumped in both."""
    def share(term, party, day):
        return alarm.strength(len(naming.get((index, term, party, day), ())),
                              offices.usual(party, day) or offices.on(party, day), offices.on(party, day))

    jumped = {party: set() for party in config.COMPOSITE_PARTIES}
    for term in event["terms"]:
        for party in config.COMPOSITE_PARTIES:
            peak = max(share(term, party, alarm.shift(event["date"], after)) for after in range(WINDOW))
            before = max(share(term, party, alarm.shift(event["date"], -back))
                         for back in range(1, alarm.BEFORE_DAYS + 1))
            if peak >= MOVED_SHARE and peak >= MOVED_RATIO * before:
                jumped[party].add(term)
    return {**{party: bool(found) for party, found in jumped.items()},
            "both": bool(set.intersection(*jumped.values()))}


def in_quiet_weeks(day: str) -> bool:
    return day[5:7] == "08" or day[5:] >= "12-20" or day[5:] <= "01-03"


def main() -> int:
    data, raw, lane, period = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    first, last = replay.PERIODS[lane][period]
    register = json.loads((ROOT / "evaluation" / "alarm" / "register.json").read_text(encoding="utf-8"))
    events = [event for event in register["events"] if first <= event["date"] <= last]
    corpus = replay.Corpus(data, lane, last)
    offices = corpus.offices()
    uses = replay.ReplayUses(corpus, offices)
    records = replay.run(uses, offices, first, last, alarm.SETTINGS)
    sounded = [record for record in records if record["status"] == "alarm"]
    want = {record["day"]: {int(uses.hot[row["word"]]) for row in record["words"] + record["loud"]}
            for record in sounded}
    text = decode.decode(raw, data, lane, want)
    for record in sounded:
        for row in record["words"] + record["loud"]:
            row["word"] = text[int(uses.hot[row["word"]])]
    words = {record["day"]: [row["word"] for row in record["words"] + record["loud"]] for record in sounded}
    naming = offices_naming(raw, lane, [event for event in events if event["core"]])
    core_index, rows = 0, []
    for event in events:
        row = {"date": event["date"], "title": event["title"], "core": event["core"], "large": event["large"],
               "catch": caught(event["date"], pattern(event["terms"]), words)}
        if event["core"]:
            row["wrote"] = wrote_about(core_index, event, naming, offices)
            core_index += 1
        rows.append(row)
    core = [row for row in rows if row["core"]]
    both = [row for row in core if row["wrote"]["both"]]
    one = {p: sum(row["wrote"][p] and not row["wrote"][q] for row in core)
           for p, q in (config.COMPOSITE_PARTIES, config.COMPOSITE_PARTIES[::-1])}
    draw = random.Random(SEED)
    placebo = tried = 0
    for event in (event for event in events if event["core"]):
        low, high = max(first, event["date"][:4] + "-01-01"), min(last, event["date"][:4] + "-12-28")
        pool = [day for day in replay.days_between(low, high)
                if abs((dt.date.fromisoformat(day) - dt.date.fromisoformat(event["date"])).days) > 7]
        for _ in range(DRAWS):
            tried += 1
            placebo += caught(draw.choice(pool), pattern(event["terms"]), words) is not None
    dates = [row for row in register["scheduled"] if first <= row["date"] <= last]
    on_dates = [{**row, "catch": caught(row["date"], pattern(row["terms"]), words, window=1)} for row in dates]
    count = replay.months(first, last)
    quiet_days = sum(in_quiet_weeks(record["day"]) for record in records)
    summary = {
        "lane": lane, "period": [first, last], "months": round(count, 1), "settings": alarm.SETTINGS,
        "method_version": alarm.METHOD_VERSION, "releases": len(corpus.releases),
        "days": {status: sum(r["status"] == status for r in records)
                 for status in ("alarm", "held", "quiet", "not_measured")},
        "alarms": len(sounded), "alarms_per_month": round(len(sounded) / count, 2),
        "core": {"caught": sum(bool(r["catch"]) for r in core), "of": len(core),
                 "interval": wilson(sum(bool(r["catch"]) for r in core), len(core))},
        "core_congress_wrote_about": {"caught": sum(bool(r["catch"]) for r in both), "of": len(both),
                                      "interval": wilson(sum(bool(r["catch"]) for r in both), len(both))},
        "core_one_party_only": one,
        "all_events": {"caught": sum(bool(r["catch"]) for r in rows), "of": len(rows)},
        "chance": {"caught": placebo, "of": tried, "share": round(placebo / max(tried, 1), 4)},
        "fixed_dates": {"alarms": sum(bool(r["catch"]) for r in on_dates), "of": len(on_dates),
                        "days": sorted({r["date"] for r in on_dates if r["catch"]})},
        "quiet_weeks": {"days": quiet_days, "alarms": sum(in_quiet_weeks(r["day"]) for r in sounded)},
    }
    (data / f"score-{lane}-{period}.json").write_text(
        json.dumps({"summary": summary, "events": rows, "alarms": sounded}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
