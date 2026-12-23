"""Run the event alarm on the day that just ended, from the statements a collect already holds.

Called by pipeline.deterministic after the day's own artifacts are written, inside its skip-and-log
belt. Two switches, both off:

  EVENT_ALARM_NOTICE    repository variable. Sends Michael one ntfy notice per alarm. Nothing public changes.
  FEATURES["event_alarm"]    writes data/derived/alarm/log.json, which the site turns into the feed and the page.

With both off nothing is computed, written or printed.

WHAT ARRIVED LATE. A day is judged only on releases first collected within alarm.LATE_DAYS days of its end, so a
backfill can fill in the days an alarm is compared with and can never sound one. The verdict on a day is therefore
the same whenever it is recomputed (docs/06 VI).

WHAT A READER SEES. Single words can be a person's surname, which the hold on capitalized names cannot catch
(docs/06 XIII). A word is shown only when most releases write it in lower case, or when it is a place on the
committed list. Any other word is counted as withheld and never printed, sent or stored.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import timedelta

from . import alarm, config, ops, phrases, privacy, readiness, util

PLACES_PATH = config.REPO_ROOT / "pipeline" / "alarm-places.json"
LOG = config.DERIVED / "alarm" / "log.json"
WARM_DAYS = 2 * alarm.CONTINUES_DAYS
SHOWN_WORDS = 5
SCHEMA_VERSION = 1


def eligible(statement: dict) -> bool:
    """The releases the phrase engine counts, for the two parties."""
    return (statement.get("lane") == config.LANE_BY_SOURCE["press_release"] and not statement.get("syndicated")
            and (statement.get("member") or {}).get("party") in config.COMPOSITE_PARTIES)


def _office(statement: dict) -> str:
    return statement["member"].get("bioguide") or statement["id"]


class Statements:
    """Eligible statements by day. A comparison day is read only for the words being compared."""

    def __init__(self, statements):
        self.by_day: dict[str, list[dict]] = defaultdict(list)
        for statement in statements:
            if eligible(statement):
                self.by_day[statement["published_at"]].append(statement)
        self.first_day = min(self.by_day) if self.by_day else None
        self._words: dict[str, set[str]] = {}
        self._plain: dict[str, str] = {}
        self._units: dict[tuple[str, str], dict[str, set]] = {}
        self.offices = {day: self.count_offices(rows) for day, rows in self.by_day.items()}

    def words(self, statement: dict) -> set[str]:
        key = statement["id"]
        if key not in self._words:
            self._words[key] = alarm.words_of(statement)
        return self._words[key]

    def _may_hold(self, statement: dict, word: str) -> bool:
        """A cheap no: the word cannot be counted where its letters are absent."""
        key = statement["id"]
        if key not in self._plain:
            self._plain[key] = (statement.get("text") or "").lower().replace("\u2019", "'")
        return all(part in self._plain[key] for part in word.split(" "))

    @staticmethod
    def count_offices(rows: list[dict]) -> dict[str, int]:
        return {party: len({_office(s) for s in rows if s["member"]["party"] == party})
                for party in config.COMPOSITE_PARTIES}

    def units(self, word: str, day: str) -> dict[str, set]:
        key = (word, day)
        if key not in self._units:
            self._units[key] = self.units_in(word, self.by_day.get(day, ()))
        return self._units[key]

    def units_in(self, word: str, rows) -> dict[str, set]:
        found: dict[str, set] = {party: set() for party in config.COMPOSITE_PARTIES}
        for statement in rows:
            if self._may_hold(statement, word) and word in self.words(statement):
                found[statement["member"]["party"]].add(phrases._unit_key(statement))
        return found


def on_time(statement: dict, day: str, *, seen_by=None) -> bool:
    """First collected within LATE_DAYS of the day's end, and by `seen_by` when that is given."""
    observed = readiness._utc(statement.get("observed_at"))
    if observed is None:
        return False
    return (observed <= readiness.day_end_utc(day) + timedelta(days=alarm.LATE_DAYS)
            and (seen_by is None or observed <= seen_by))


class View:
    """What alarm.judge_day asks for, on one day: that day on time, every other day in full."""

    def __init__(self, source: Statements, day: str, *, seen_by=None):
        self.source, self.day = source, day
        self.today = [s for s in source.by_day.get(day, ()) if on_time(s, day, seen_by=seen_by)]
        released = {**source.offices, day: source.count_offices(self.today)}
        self.offices = alarm.Offices({party: {value: row[party] for value, row in released.items()}
                                      for party in config.COMPOSITE_PARTIES}, source.first_day or day)
        self._today: dict[str, dict[str, set]] = {}
        for statement in self.today:
            for word in source.words(statement):
                parties = self._today.setdefault(word, {party: set() for party in config.COMPOSITE_PARTIES})
                parties[statement["member"]["party"]].add(phrases._unit_key(statement))

    def words(self, day: str) -> list[str]:
        """Only the judged day is ever listed; the others are asked about word by word."""
        if day != self.day:
            raise ValueError(f"this view lists {self.day}, not {day}")
        return sorted(word for word, parties in self._today.items() if all(parties.values()))

    def units(self, word: str, day: str, party: str) -> set:
        if day == self.day:
            return self._today.get(word, {}).get(party, set())
        return self.source.units(word, day)[party]

    def count(self, word: str, day: str, party: str) -> int:
        return len(self.units(word, day, party))


def judge(source: Statements, day: str, *, seen_by=None, settings: dict | None = None) -> tuple[dict, View]:
    """One day's verdict. Earlier alarms are worked out only when this day would sound."""
    settings = settings or alarm.SETTINGS
    view = View(source, day, seen_by=seen_by)
    record = alarm.judge_day(day, view, view.offices, [], settings)
    if record["status"] in ("alarm", "held"):
        running: list[dict] = []
        for back in range(WARM_DAYS, 0, -1):
            before = alarm.shift(day, -back)
            if before <= source.first_day:
                continue
            earlier = View(source, before)
            found = alarm.judge_day(before, earlier, earlier.offices, running, settings)
            if found["status"] in ("alarm", "held"):
                running.append(found)
        record = alarm.judge_day(day, view, view.offices, running, settings)
    return record, view


def places() -> frozenset[str]:
    return frozenset(json.loads(PLACES_PATH.read_text(encoding="utf-8"))["places"])


def may_show(word: str, statements: list[dict], known: frozenset[str]) -> bool:
    if privacy.is_suppressed(word):
        return False
    if word in known:
        return True
    pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(word)}(?:['\u2019]s)?(?![A-Za-z0-9])", re.IGNORECASE)
    using = lower = 0
    for statement in statements:
        forms = [match.group(0) for match in pattern.finditer(statement.get("text") or "")]
        if forms:
            using += 1
            lower += any(form[0].islower() and not re.search(r"[A-Z]", form) for form in forms)
    return bool(using) and 2 * lower >= using


def public_record(record: dict, view: View) -> dict:
    """The part of a verdict that may leave the process: words cleared to show, counts and dates."""
    known, words, withheld = places(), [], 0
    released = {party: len({_office(s) for s in view.today if s["member"]["party"] == party})
                for party in config.COMPOSITE_PARTIES}
    for kind in ("words", "loud"):
        for row in record[kind]:
            using = [s for s in view.today if row["word"] in view.source.words(s)]
            if not may_show(row["word"], using, known):
                withheld += kind == "words"
                continue
            words.append({"word": row["word"], "new": kind == "words",
                          "offices": {party: len({_office(s) for s in using if s["member"]["party"] == party})
                                      for party in config.COMPOSITE_PARTIES}})
    shown = [row for row in words if row["new"]][:SHOWN_WORDS]
    shown += [row for row in words if not row["new"]][:SHOWN_WORDS]
    out = {"day": record["day"], "status": record["status"], "offices_released": released, "words": shown,
           "new_words": len(record["words"]), "new_words_withheld": withheld,
           "method_version": alarm.METHOD_VERSION}
    if record.get("missing_days"):
        out["missing_days"] = record["missing_days"]
    return out


def sentence(record: dict) -> str:
    """Plain facts, no cause and no motive."""
    released = record["offices_released"]
    lines = [f"On {record['day']}, offices of both parties used the same new words far more than usual."]
    if record["status"] == "held":
        lines.append(f"This is held, not sounded: {len(record['missing_days'])} of the days it is compared with "
                     "have no data, so the words may not be new.")
    for row in record["words"][:3]:
        lines.append(f"\"{row['word']}\": {row['offices']['D']} of {released['D']} Democratic offices and "
                     f"{row['offices']['R']} of {released['R']} Republican offices that released statements.")
    if not record["words"]:
        lines.append(f"All {record['new_words']} new words may be names, so none is shown.")
    return " ".join(lines)


def update_log(log: dict, verdicts: list[dict], product_day: str) -> dict:
    """Add this run's verdicts. An alarm, once sounded, stays; a day no run judged says so."""
    days = dict(log.get("days") or {})
    alarms = {row["day"]: row for row in log.get("alarms") or []}
    for verdict in verdicts:
        day = verdict["day"]
        if (alarms.get(day) or {}).get("status") == "alarm":
            continue
        days[day] = verdict["status"]
        alarms.pop(day, None)
        if verdict["status"] in ("alarm", "held"):
            alarms[day] = verdict
    cursor = min(days, default=product_day)
    while cursor < product_day:
        days.setdefault(cursor, "not_judged")
        cursor = alarm.shift(cursor, 1)
    return {"schema_version": SCHEMA_VERSION, "method_version": alarm.METHOD_VERSION, "through": product_day,
            "days": dict(sorted(days.items())), "alarms": [alarms[day] for day in sorted(alarms)]}


def _notify(title: str, message: str) -> bool:
    """One private notice. Without a topic nothing is printed: the run's log is public."""
    if not config.env("NTFY_TOPIC", ""):
        return False
    return any(ops.ntfy(title, message, priority="high").get("sent") for _attempt in range(3))


def run(statements, *, product_day: str, previous: dict | None = None, notify=None, log_path=None) -> list[dict]:
    """Judge the days that can still change. `previous` is the last collect's manifest."""
    public, private = config.feature_on("event_alarm"), config.alarm_notice_enabled()
    if not (public or private):
        return []
    source = Statements(statements)
    if source.first_day is None:
        return []
    seen_by = readiness._utc(((previous or {}).get("source_freshness") or {}).get("pushed_at"))
    verdicts, undelivered = [], 0
    for back in range(alarm.LATE_DAYS, -1, -1):
        day = alarm.shift(product_day, -back)
        if day <= source.first_day:
            continue
        record, view = judge(source, day)
        verdict = public_record(record, view)
        verdicts.append(verdict)
        if private and record["status"] in ("alarm", "held"):
            told = seen_by is not None and judge(source, day, seen_by=seen_by)[0]["status"] == record["status"]
            if not told:
                title = "OnScript alarm" if record["status"] == "alarm" else "OnScript alarm held"
                undelivered += not (notify or _notify)(title, sentence(verdict))
    if public:
        path = log_path or LOG
        util.write_json(path, update_log(util.read_json(path, {}) or {}, verdicts, product_day))
    print(f"[alarm] judged {len(verdicts)} day(s)")
    if undelivered:
        raise RuntimeError("a notice was not delivered")
    return verdicts
