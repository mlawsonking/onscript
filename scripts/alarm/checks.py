"""Checks on the event alarm that need the replayed corpus: symmetry, gaps, late releases, and the production path.

  python scripts/alarm/checks.py swap     DATA LANE
  python scripts/alarm/checks.py gaps     DATA LANE INDEX COUNT     # INDEX of COUNT parallel shares
  python scripts/alarm/checks.py arrival  DATA HOURS                # only releases collected within HOURS of a day's end
  python scripts/alarm/checks.py daily    DATA RAW DAY [DAY ...]    # pipeline.alarm_daily against the replay

Each prints one JSON object. The days a gap is tried on are drawn with seed 20261223: ten weekdays with data and
five alarm days. Nothing here chooses a setting.
"""
from __future__ import annotations

import datetime as dt
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "alarm"))

import replay  # noqa: E402
from pipeline import alarm, readiness  # noqa: E402

SEED = 20261223
REAL_COLLECTION_FROM = "2026-04-15"      # earlier releases were collected in one pass, after the fact


def judged(corpus, first: str, last: str, uses=None) -> dict[str, dict]:
    uses = uses or replay.ReplayUses(corpus, corpus.offices())
    records = replay.run(uses, uses.offices, first, last, alarm.SETTINGS)
    return {record["day"]: {"status": record["status"], "words": sorted(int(uses.hot[row["word"]])
                                                                        for row in record["words"])}
            for record in records}


def sounded(days: dict[str, dict]) -> set[str]:
    return {day for day, record in days.items() if record["status"] == "alarm"}


def swap(data: Path, lane: str) -> dict:
    first, last = replay.PERIODS[lane]["test"]
    corpus = replay.Corpus(data, lane, last)
    one, other = judged(corpus, first, last), judged(corpus.swapped(), first, last)
    return {"days": len(one), "different": sorted(day for day in one if one[day] != other[day])}


def gaps(data: Path, lane: str, index: int, count: int) -> dict:
    first, last = replay.PERIODS[lane]["test"]
    corpus = replay.Corpus(data, lane, last)
    saved = json.loads((data / f"score-{lane}-test.json").read_text(encoding="utf-8"))
    alarms = {row["day"] for row in saved["alarms"]}
    present = sorted({row[0] for row in corpus.releases if first <= row[0]
                      and dt.date.fromisoformat(row[0]).weekday() < 5} - alarms)
    draw = random.Random(SEED)
    days = draw.sample(present, 10) + draw.sample(sorted(alarms), 5)
    out = []
    for day in days[index::count]:
        # A gap can only reach the days compared with it: the next month and a half, and the same dates in later years.
        after = min(last, alarm.shift(day, 45))
        less = corpus.filtered(lambda row: row[0] != day)
        uses = replay.ReplayUses(less, less.offices())
        found = judged(less, day, after, uses)
        new = sounded(found) - alarms
        for year in range(int(day[:4]) + 1, int(last[:4]) + 1):
            low = max(first, alarm.shift(alarm.same_date_in(day, year), -40))
            high = min(last, alarm.shift(alarm.same_date_in(day, year), 12))
            if low <= high:
                new |= sounded(judged(less, low, high, uses)) - alarms
        out.append({"day": day, "was_alarm": day in alarms, "status": found[day]["status"], "new_alarms": sorted(new),
                    "held": sorted(value for value, record in found.items() if record["status"] == "held")})
    return {"tried": out}


class OneDay:
    """One day from `cut`, every other day from `full`: what the daily run sees when it judges that day."""

    def __init__(self, full, cut, day: str):
        self.full, self.cut, self.day = full, cut, day
        active = {party: {**full.offices.active[party], day: cut.offices.on(party, day)} for party in replay.PARTIES}
        self.offices = alarm.Offices(active, full.offices.first_day)

    def _from(self, day):
        return self.cut if day == self.day else self.full

    def words(self, day):
        return self._from(day).words(day)

    def count(self, word, day, party):
        return self._from(day).count(word, day, party)

    def units(self, word, day, party):
        source = self._from(day)
        return {source.unit_names[index] for index in source.units(word, day, party)}


def arrival(data: Path, hours: float) -> dict:
    """The days collected live, each judged on what had arrived HOURS after it ended."""
    _first, last = replay.PERIODS["scraped"]["test"]

    def in_time(row) -> bool:
        observed = readiness._utc(row[4])
        return row[0] < REAL_COLLECTION_FROM or (
            observed is not None and observed <= readiness.day_end_utc(row[0]) + dt.timedelta(hours=hours))
    corpus = replay.Corpus(data, "scraped", last)
    late = corpus.filtered(in_time)
    hot = set(replay.ReplayUses(late, late.offices()).hot.tolist())
    full = replay.ReplayUses(corpus, corpus.offices(), also=hot)
    cut = replay.ReplayUses(late, late.offices(), also=full.hot.tolist())
    assert (full.hot == cut.hot).all()                      # one numbering of the words
    found, running = {}, []
    for day in replay.days_between(alarm.shift(REAL_COLLECTION_FROM, -28), last):
        view = OneDay(full, cut, day)
        record = alarm.judge_day(day, view, view.offices, running, alarm.SETTINGS)
        if record["status"] in ("alarm", "held"):
            running.append(record)
        found[day] = record["status"]
    rows = [row for row in corpus.releases if row[0] >= REAL_COLLECTION_FROM]
    live = {day: status for day, status in found.items() if day >= REAL_COLLECTION_FROM}
    return {"hours": hours, "alarms": sorted(day for day in live if live[day] == "alarm"),
            "held": sorted(day for day in live if live[day] == "held"),
            "not_measured": sum(status == "not_measured" for status in live.values()), "days": len(live),
            "releases": len(rows), "in_time": sum(map(in_time, rows))}


def daily(data: Path, raw: Path, days: list[str]) -> dict:
    """The code the daily run uses, on normalized releases, must reach the replay's verdict."""
    import extract
    from pipeline import alarm_daily, normalize, roster
    roster._CACHE = data / "roster-scraped.json"
    months = set()
    for day in days:
        months |= {alarm.shift(day, -back)[:7] for back in (0, 30, 60)}
        for year in range(2020, int(day[:4])):
            centre = alarm.same_date_in(day, year)
            months |= {alarm.shift(centre, off)[:7] for off in (-40, 0, 12)}
    statements = []
    for month in sorted(value for value in months if value >= "2020-10"):
        rows = normalize.normalize_records(extract.records(raw, "scraped", month), run_id="check",
                                           roster=roster.load())
        statements += [row for row in rows if row["published_at"][:7] == month]
    for row in statements:                                  # collected after the fact: judge as if on time
        row["observed_at"] = f"{row['published_at']}T12:00:00Z"
    source = alarm_daily.Statements(statements)
    source.first_day = replay.FIRST["scraped"]
    last = replay.PERIODS["scraped"]["test"][1]
    corpus = replay.Corpus(data, "scraped", last)
    offices = corpus.offices()
    uses = replay.ReplayUses(corpus, offices)
    out = []
    for day in days:
        record, _view = alarm_daily.judge(source, day)
        words = sorted(extract.gram_hash(row["word"]) for row in record["words"])
        old = replay.run(uses, offices, day, day, alarm.SETTINGS, warm=alarm_daily.WARM_DAYS)[0]
        same = words == sorted(int(uses.hot[row["word"]]) for row in old["words"])
        out.append({"day": day, "daily": record["status"], "replay": old["status"], "same_words": same})
    return {"days": out}


def main() -> int:
    mode, data, rest = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    result = {"swap": lambda: swap(data, rest[0]), "gaps": lambda: gaps(data, rest[0], int(rest[1]), int(rest[2])),
              "arrival": lambda: arrival(data, float(rest[0])),
              "daily": lambda: daily(data, Path(rest[0]), rest[1:])}[mode]()
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
