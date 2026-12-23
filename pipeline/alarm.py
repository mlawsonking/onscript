"""The event alarm: on this day, far more offices of one party than usual used the same new words.

The definition, the past events and the pass marks were fixed in evaluation/alarm/PREREGISTRATION.md
before any result was read; the measured record is in evaluation/alarm/RESULTS.md. The alarm describes
the day it sounds on. It predicts nothing (docs/10 tested prediction and retired it), it names no cause,
and it never says that anyone coordinated.

Dark behind FEATURES["event_alarm"]. The core below is pure: the caller passes the counts and the clock.

WHAT IS COUNTED. A use is a distinct source unit (phrases._unit_key), so a joint release counts once
however many offices signed it. Offices are what a reader is shown.

WHAT A GAP DOES (docs/06 XVII, a gap is not quiet):
  * a day is called quiet only when enough releases arrived to say so;
  * when a day the comparison needs is missing, a phrase that looks new might not be. The alarm is then
    HELD: recorded with the missing day named, and not sounded;
  * a day is judged for LATE_DAYS days after it ends. What arrives later is recorded as late and never
    sounds.
"""
from __future__ import annotations

import statistics
from datetime import date, timedelta

from . import config

METHOD_VERSION = "event-alarm-v1"

BEFORE_DAYS = 28          # the days a phrase has to be new against
YEARLY_DAYS = 10          # the same date in earlier years, give or take
USUAL_WEEKDAYS = 20       # weekdays with data behind the usual number of offices
MIN_WEEKDAYS = 10         # fewer than this in the last BEFORE_DAYS and nothing can be judged
CONTINUES_DAYS = 14       # an alarm keeps its subject this long
CONTINUES_SHARE = 0.5
LATE_DAYS = 3
SAME_WEEKDAYS = 6         # weeks behind the expected size of a Tuesday, a Saturday, ...
MIN_EXPECTED = 5          # below this many expected offices a day is too thin to call quiet
INCOMPLETE_SHARE = 0.40   # readiness.READY_RATIO, applied to offices
SHOWN_PHRASES = 3


def shift(day: str, days: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=days)).isoformat()


def same_date_in(day: str, year: int) -> str:
    value = date.fromisoformat(day)
    try:
        return value.replace(year=year).isoformat()
    except ValueError:                                     # February 29
        return value.replace(year=year, day=28).isoformat()


class Offices:
    """How many offices of each party released anything, by day, and what that says about the day."""

    def __init__(self, active: dict[str, dict[str, int]], first_day: str):
        self.active = active
        self.first_day = first_day
        self._usual: dict[tuple[str, str], int | float | None] = {}
        self._missing: dict[tuple[str, str], bool] = {}

    def on(self, party: str, day: str) -> int:
        return int((self.active.get(party) or {}).get(day) or 0)

    def usual(self, party: str, day: str) -> float | None:
        """Median offices over the last USUAL_WEEKDAYS weekdays that have data; None with too few."""
        key = (party, day)
        if key not in self._usual:
            recent = [self.on(party, shift(day, -back)) for back in range(1, BEFORE_DAYS + 1)
                      if date.fromisoformat(shift(day, -back)).weekday() < 5]
            if sum(1 for count in recent if count) < MIN_WEEKDAYS:
                self._usual[key] = None
            else:
                found, cursor = [], day
                while len(found) < USUAL_WEEKDAYS and cursor > self.first_day:
                    cursor = shift(cursor, -1)
                    if date.fromisoformat(cursor).weekday() < 5 and self.on(party, cursor):
                        found.append(self.on(party, cursor))
                self._usual[key] = float(statistics.median(found))
        return self._usual[key]

    def expected(self, party: str, day: str) -> float:
        """Median offices over the last SAME_WEEKDAYS same weekdays the source covers, zeros included."""
        prior = [shift(day, -7 * week) for week in range(1, SAME_WEEKDAYS + 1)]
        prior = [value for value in prior if value >= self.first_day]
        return float(statistics.median([self.on(party, value) for value in prior])) if prior else 0.0

    def missing(self, party: str, day: str) -> bool:
        """Nothing at all on a day that should have had releases."""
        key = (party, day)
        if key not in self._missing:
            self._missing[key] = (day >= self.first_day and self.on(party, day) == 0
                                  and self.expected(party, day) >= MIN_EXPECTED)
        return self._missing[key]

    def state(self, party: str, day: str) -> str:
        """`measured`, or the reason this day cannot be called quiet for this party."""
        if self.usual(party, day) is None:
            return "no_baseline"
        if self.missing(party, day):
            return "missing"
        expected = self.expected(party, day)
        if expected < MIN_EXPECTED:
            return "thin"
        if self.on(party, day) < INCOMPLETE_SHARE * expected:
            return "incomplete"
        return "measured"


class EngineUses:
    """Uses read from a finished phrases.PhraseEngine. Every phrase that ever reached
    config.SYNC_MIN_MEMBERS units on a day is there with its whole history."""

    def __init__(self, occ: dict):
        self.occ = occ
        self._by_day: dict[str, list[str]] = {}

    def prepare(self, days) -> None:
        """One walk over the engine for all the days a run will judge."""
        wanted = {day: [] for day in days}
        for phrase, by_day in self.occ.items():
            for day in wanted.keys() & by_day.keys():
                wanted[day].append(phrase)
        self._by_day.update(wanted)

    def phrases(self, day: str, party: str, least: int):
        if day not in self._by_day:
            self.prepare([day])
        return sorted(phrase for phrase in self._by_day[day]
                      if len(self.occ[phrase][day].get(party) or ()) >= least)

    def units(self, phrase: str, day: str, party: str) -> set:
        return set(((self.occ.get(phrase) or {}).get(day) or {}).get(party) or ())

    def count(self, phrase: str, day: str, party: str) -> int:
        return len(((self.occ.get(phrase) or {}).get(day) or {}).get(party) or ())


def strength(uses: int, usual: float, on_day: int) -> float:
    """Uses over the larger of the usual offices and the offices that released that day."""
    return uses / max(usual, on_day, 1)


def comparison_days(day: str, first_day: str) -> tuple[list[str], list[str]]:
    """The 28 days before, and the days around the same date in every earlier year covered."""
    before = [value for value in (shift(day, -back) for back in range(BEFORE_DAYS, 0, -1))
              if value >= first_day]
    yearly = []
    for year in range(int(first_day[:4]), int(day[:4])):
        centre = same_date_in(day, year)
        yearly += [value for value in (shift(centre, off) for off in range(-YEARLY_DAYS, YEARLY_DAYS + 1))
                   if first_day <= value < before[0]] if before else []
    return before, yearly


def _highest(uses, offices: Offices, phrase, party: str, days: list[str]) -> tuple[float, str | None, int]:
    top, when, count = 0.0, None, 0
    for value in days:
        found = uses.count(phrase, value, party)
        if found:
            usual = offices.usual(party, value) or offices.on(party, value)
            level = strength(found, usual, offices.on(party, value))
            if level > top:
                top, when, count = level, value, found
    return top, when, count


def judge_day(day: str, uses, offices: Offices, alarms: list[dict], settings: dict) -> dict:
    """Judge one day. `alarms` are earlier day records that sounded or were held."""
    least_strength, ratio, least_uses = settings["strength"], settings["ratio"], settings["uses"]
    before, yearly = comparison_days(day, offices.first_day)
    earlier = sorted({(phrase) for record in alarms
                      if shift(day, -CONTINUES_DAYS) <= record["day"] < day
                      for party in record["parties"].values() for phrase in party.get("qualified", ())})
    parties = {}
    for party in config.COMPOSITE_PARTIES:
        state, usual, on_day = offices.state(party, day), offices.usual(party, day), offices.on(party, day)
        row = {"state": state, "offices": on_day, "usual_offices": usual}
        parties[party] = row
        if usual is None or not on_day:
            continue
        qualified, rows = [], []
        for phrase in uses.phrases(day, party, least_uses):
            count = uses.count(phrase, day, party)
            level = strength(count, usual, on_day)
            if level < least_strength:
                continue
            recent, _when, recent_uses = _highest(uses, offices, phrase, party, before)
            if level < ratio * recent:
                continue
            if level < ratio * _highest(uses, offices, phrase, party, yearly)[0]:
                continue
            qualified.append(phrase)
            rows.append({"phrase": phrase, "uses": count, "strength": round(level, 4),
                         "most_uses_before": recent_uses})
        if not qualified:
            continue
        carried = set()
        for phrase in earlier:
            carried |= uses.units(phrase, day, party)
        fresh = []
        for item in rows:
            units = uses.units(item["phrase"], day, party)
            if len(units & carried) < CONTINUES_SHARE * len(units):
                fresh.append(item)
        row["qualified"] = qualified
        if fresh:
            fresh.sort(key=lambda item: (-item["uses"], -len(str(item["phrase"])), str(item["phrase"])))
            row["new"] = fresh
            row["missing_days"] = [value for value in yearly + before if offices.missing(party, value)]
    sounding = [party for party, row in parties.items() if row.get("new") and not row["missing_days"]]
    held = [party for party, row in parties.items() if row.get("new") and row["missing_days"]]
    if sounding:
        status = "alarm"
    elif held:
        status = "held"
    elif all(row["state"] == "measured" for row in parties.values()):
        status = "quiet"
    else:
        status = "not_measured"
    return {"day": day, "status": status, "sounding": sounding, "held": held, "parties": parties}
