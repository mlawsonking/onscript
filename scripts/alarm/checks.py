"""Checks on the event alarm that need the replayed corpus: symmetry, gaps, late releases, and the production path.

  python scripts/alarm/checks.py swap     DATA LANE
  python scripts/alarm/checks.py gaps     DATA LANE INDEX COUNT     # INDEX of COUNT parallel shares
  python scripts/alarm/checks.py arrival  DATA HOURS                # only releases collected within HOURS of a day's end
  python scripts/alarm/checks.py depth    DATA YEAR [YEAR ...]      # the rule on only the years the daily run holds
  python scripts/alarm/checks.py reach    DATA RAW LANE             # how many offices named each core event
  python scripts/alarm/checks.py daily    DATA RAW                  # pipeline.alarm_daily against the replay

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


def shallow(full, year: int):
    """The corpus as the daily run holds it: nothing before January 1 of the year before."""
    last = min(f"{year}-12-31", replay.PERIODS["scraped"]["test"][1])
    corpus = full.filtered(lambda row: f"{year - 1}-01-01" <= row[0] <= last)
    corpus.first = f"{year - 1}-01-01"
    return corpus, last


def depth(data: Path, years: list[int]) -> dict:
    first, last = replay.PERIODS["scraped"]["test"]
    full, out = replay.Corpus(data, "scraped", last), {"alarms": {}, "held": {}}
    for year in years:
        corpus, end = shallow(full, year)
        uses = replay.ReplayUses(corpus, corpus.offices())
        for record in replay.run(uses, uses.offices, max(first, f"{year}-01-01"), end, alarm.SETTINGS):
            if record["status"] == "held":
                out["held"][record["day"]] = record["missing_days"]
            if record["status"] == "alarm":
                own = 0                                      # words twice their 28-day high in each party alone
                for row in record["words"]:
                    before = [alarm.level(uses, uses.offices, row["word"], alarm.shift(record["day"], -back))["parties"]
                              for back in range(1, alarm.BEFORE_DAYS + 1)]
                    now = alarm.level(uses, uses.offices, row["word"], record["day"])["parties"]
                    own += all(now[p] >= alarm.SETTINGS["ratio"] * max(day[p] for day in before) for p in now)
                out["alarms"][record["day"]] = {"new_words": len(record["words"]), "new_in_each_party": own}
    return out


def reach(data: Path, raw: Path, lane: str) -> dict:
    """Each core event's highest share of each party's offices naming any of its terms, on one of its four days."""
    import score
    first, last = replay.PERIODS[lane]["test"]
    register = json.loads((ROOT / "evaluation" / "alarm" / "register.json").read_text(encoding="utf-8"))
    events = [event for event in register["events"] if event["core"] and first <= event["date"] <= last]
    offices, naming = replay.Corpus(data, lane, last).offices(), score.offices_naming(raw, lane, events)
    out = []
    for index, event in enumerate(events):
        share = {}
        for party in replay.PARTIES:
            share[party] = 0.0
            for after in range(score.WINDOW):
                day = alarm.shift(event["date"], after)
                named = set().union(*(naming.get((index, term, party, day), ()) for term in event["terms"]))
                on_day = offices.on(party, day)
                share[party] = max(share[party], alarm.strength(len(named), offices.usual(party, day) or on_day, on_day))
        out.append({"date": event["date"], "title": event["title"], **{p: round(v, 2) for p, v in share.items()}})
    quarter = [sum(row[p] >= 0.25 for p in replay.PARTIES) for row in out]
    return {"events": out, "both": quarter.count(2), "one": quarter.count(1), "neither": quarter.count(0)}


def _month(job) -> list[dict]:
    import extract
    from pipeline import normalize, roster
    data, raw, month = job
    roster._CACHE = data / "roster-scraped.json"
    rows = normalize.normalize_records(extract.records(raw, "scraped", month), run_id="check", roster=roster.load())
    keep = ("id", "published_at", "text", "lane", "syndicated", "observed_at", "joint_group", "member", "url")
    return [{key: row.get(key) for key in keep} for row in rows if row["published_at"][:7] == month]


def daily(data: Path, raw: Path) -> dict:
    """The code of the daily run, on normalized releases, must reach the replay's verdict with the same words.

    2026 at the depth the daily run holds: every day that sounds or is held, and 15 drawn from the others."""
    from concurrent.futures import ProcessPoolExecutor

    import extract
    from pipeline import alarm_daily
    corpus, last = shallow(replay.Corpus(data, "scraped", replay.PERIODS["scraped"]["test"][1]), 2026)
    uses = replay.ReplayUses(corpus, corpus.offices())
    old = {row["day"]: row for row in replay.run(uses, uses.offices, "2026-01-01", last, alarm.SETTINGS)}
    loud = sorted(day for day, row in old.items() if row["status"] in ("alarm", "held"))
    days = loud + random.Random(SEED).sample(sorted(set(old) - set(loud)), 15)
    months = [f"{year}-{month:02d}" for year in (2025, 2026) for month in range(1, 13)]
    with ProcessPoolExecutor(3) as pool:
        statements = [row for rows in pool.map(_month, [(data, raw, month) for month in months]) for row in rows
                      if row["published_at"] <= last]
    for row in statements:                                  # the replay had everything: judge as if it was on time
        row["observed_at"] = f"{row['published_at']}T12:00:00Z"
    source, out, shown = alarm_daily.Statements(statements), [], {}
    for day in days:
        record, view = alarm_daily.judge(source, day)
        same = (sorted(extract.gram_hash(row["word"]) for row in record["words"])
                == sorted(int(uses.hot[row["word"]]) for row in old[day]["words"]))
        out.append({"day": day, "daily": record["status"], "replay": old[day]["status"], "same_words": same})
        if record["status"] in ("alarm", "held"):
            shown[day] = alarm_daily.public_record(record, view)
    (data / "shown.json").write_text(json.dumps(shown, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"statements": len(statements), "agree": sum(r["daily"] == r["replay"] and r["same_words"] for r in out),
            "of": len(out), "days": out}


def main() -> int:
    mode, data, rest = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    result = {"swap": lambda: swap(data, rest[0]), "gaps": lambda: gaps(data, rest[0], int(rest[1]), int(rest[2])),
              "arrival": lambda: arrival(data, float(rest[0])),
              "depth": lambda: depth(data, [int(year) for year in rest]),
              "reach": lambda: reach(data, Path(rest[0]), rest[1]),
              "daily": lambda: daily(data, Path(rest[0]))}[mode]()
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
