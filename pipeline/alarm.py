"""The event alarm: on this day, in both parties at once, far more offices than usual used the same new words.

The definition, the past events and the pass marks were fixed in evaluation/alarm/PREREGISTRATION.md
and PREREGISTRATION-2.md before the test; the measured record is in evaluation/alarm/RESULTS.md. The alarm describes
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

from . import boilerplate, config

METHOD_VERSION = "event-alarm-v2"

# Chosen on tuning days only and fixed in evaluation/alarm/PREREGISTRATION-2.md before the test.
SETTINGS = {"both": 0.25, "weaker": 0.20, "ratio": 2, "words": 3}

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
LOUDER = 1.25             # an alarm already under way sounds again only when it gets this much louder
LOUD_AVERAGE = 2.0        # a word is loud when it reaches this many times its 28-day average


# Words that say when a release was written or that it is a release. They surge with the calendar, not with
# an event. One list for both parties.
CALENDAR_WORDS = frozenset("""
monday tuesday wednesday thursday friday saturday sunday january february march april may june july august
september october november december today tonight yesterday tomorrow morning afternoon
evening day days week weekend month months year years hour hours ago
statement statements release released releases issued following announced announce announces said says
washington d.c dc press contact office
""".split())


def words_of(statement: dict) -> set[str]:
    """The words and two-word phrases a release counts for.

    The tokenizer, the sentence bounds, the boilerplate list and the hold on people's names are
    phrases.py's own, so a word inside a withheld name is not counted here either."""
    from . import phrases, privacy
    text = statement.get("text") or ""
    held = [(row["start_char"], row["end_char"]) for row in privacy.person_spans(text, statement=statement)
            if row["classification"] in {"private", "quarantine"}]
    held_before = phrases._held_prefix(text, held)
    out: set[str] = set()
    for tokens in phrases._sentence_token_spans(text):
        tokens = [(_plain(word), start, end) for word, start, end in tokens]
        free = [held_before[end] == held_before[start] and _counts(word) for word, start, end in tokens]
        for index, (word, start, _end) in enumerate(tokens):
            if free[index] and word not in boilerplate.STOPWORDS:
                out.add(word)
            if index + 1 < len(tokens) and free[index] and free[index + 1]:
                pair = f"{word} {tokens[index + 1][0]}"
                after = tokens[index + 1]
                if (held_before[after[2]] == held_before[start]
                        and boilerplate.content_word_count(pair) == 2
                        and not boilerplate.is_boilerplate_ngram(pair)):
                    out.add(pair)
    return out


def _plain(word: str) -> str:
    """One spelling per word: a curly apostrophe is a straight one, and "russia's" is "russia"."""
    word = word.replace("\u2019", "'")
    return word[:-2] if word.endswith("'s") and len(word) > 3 else word


def _counts(word: str) -> bool:
    return len(word) > 2 and any(letter.isalpha() for letter in word) and word not in CALENDAR_WORDS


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
        self._missing: dict[str, bool] = {}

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

    def missing(self, day: str) -> bool:
        """Nothing from either party on a day that should have had releases.

        One party alone at zero is ordinary around a holiday while the source is small; a source that
        failed takes both."""
        if day not in self._missing:
            parties = config.COMPOSITE_PARTIES
            self._missing[day] = (day >= self.first_day and not any(self.on(party, day) for party in parties)
                                  and sum(self.expected(party, day) for party in parties) >= 2 * MIN_EXPECTED)
        return self._missing[day]

    def state(self, party: str, day: str) -> str:
        """`measured`, or the reason this day cannot be called quiet for this party."""
        if self.usual(party, day) is None:
            return "no_baseline"
        if self.missing(day):
            return "missing"
        expected = self.expected(party, day)
        if expected < MIN_EXPECTED:
            return "thin"
        if self.on(party, day) < INCOMPLETE_SHARE * expected:
            return "incomplete"
        return "measured"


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


def level(uses, offices: Offices, word, day: str) -> dict:
    """One word on one day: its strength in each party, their mean, and the weaker of the two."""
    parties = {}
    for party in config.COMPOSITE_PARTIES:
        count = uses.count(word, day, party)
        on_day = offices.on(party, day)
        parties[party] = strength(count, offices.usual(party, day) or on_day, on_day) if count else 0.0
    return {"parties": parties, "both": sum(parties.values()) / len(parties), "weaker": min(parties.values())}


def history(uses, offices: Offices, word, days: list[str]) -> list[float]:
    return [level(uses, offices, word, day)["both"] for day in days]


def reaches(uses, now: dict, word, day: str, settings: dict) -> bool:
    """Is the word loud enough, in both parties, on enough separate releases?"""
    return (now["both"] >= settings["both"] and now["weaker"] >= settings["weaker"]
            and all(uses.count(word, day, party) >= config.SYNC_MIN_MEMBERS
                    for party in config.COMPOSITE_PARTIES))


def judge_day(day: str, uses, offices: Offices, alarms: list[dict], settings: dict) -> dict:
    """Judge one day. `alarms` are the earlier day records that sounded or were held."""
    before, yearly = comparison_days(day, offices.first_day)
    states = {party: {"state": offices.state(party, day), "offices": offices.on(party, day),
                      "usual_offices": offices.usual(party, day)} for party in config.COMPOSITE_PARTIES}
    record = {"day": day, "status": "quiet", "parties": states, "words": [], "loud": []}
    if any(row["state"] != "measured" for row in states.values()):
        record["status"] = "not_measured"
    if any(row["usual_offices"] is None or not row["offices"] for row in states.values()):
        return record
    for word in uses.words(day):
        now = level(uses, offices, word, day)
        if not reaches(uses, now, word, day, settings):
            continue
        row = {"word": word, "both": round(now["both"], 4), "weaker": round(now["weaker"], 4),
               "uses": {party: uses.count(word, day, party) for party in config.COMPOSITE_PARTIES}}
        recent = history(uses, offices, word, before)
        new = now["both"] >= settings["ratio"] * max(recent, default=0.0)
        if new and now["both"] >= settings["ratio"] * max(history(uses, offices, word, yearly), default=0.0):
            record["words"].append(row)
        else:
            average = sum(recent) / max(len(recent), 1)
            if average and now["both"] >= LOUD_AVERAGE * average:
                record["loud"].append({**row, "times_average": round(now["both"] / average, 1)})
    order = lambda row: (-row["both"], str(row["word"]))
    record["words"].sort(key=order)
    record["loud"].sort(key=lambda row: (-row["times_average"], str(row["word"])))
    if len(record["words"]) < settings["words"]:
        return record
    running = [old for old in alarms if shift(day, -CONTINUES_DAYS) <= old["day"] < day]
    known = {row["word"] for old in running for row in old["words"]}
    total = carried = 0
    for party in config.COMPOSITE_PARTIES:
        now_using = set().union(*(uses.units(row["word"], day, party) for row in record["words"]))
        then = set().union(*(uses.units(word, day, party) for word in known))
        total += len(now_using)
        carried += len(now_using & then)
    if carried >= CONTINUES_SHARE * total:
        loudest = max(row["both"] for old in running for row in old["words"])
        if record["words"][0]["both"] < LOUDER * loudest:
            record["continues"] = True
            return record
    gone = [value for value in yearly + before if offices.missing(value)]
    record["status"] = "held" if gone else "alarm"
    if gone:
        record["missing_days"] = gone
    return record
