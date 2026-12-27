"""Run the event alarm on the day that just ended, from the statements a collect already holds.

Called by pipeline.deterministic after the day's own artifacts are written, inside its skip-and-log
belt. Two switches, both off:

  EVENT_ALARM_NOTICE    repository variable. Sends Michael one ntfy notice per alarm. Nothing public changes.
  FEATURES["event_alarm"]    writes data/derived/alarm/log.json, which the site turns into the feed and the page.

With both off nothing is computed, written or printed.

WHAT ARRIVED LATE. A day is judged only on releases first collected within alarm.LATE_DAYS days of its end, so a
backfill can fill in the days an alarm is compared with and can never sound one for an old day. Filling in a
missing day can turn a held alarm into one that sounds while its day is still in the window; that is told.

WHAT WAS TOLD. The manifest is public and an alarm may be private, so the manifest keeps one keyed code per judged
day, for quiet days and alarms alike. The next run compares codes. A notice that could not be delivered leaves a
code that matches nothing and is sent again; a run that dies before its manifest is saved may repeat one.

WHAT A READER SEES. A single word can be a person's name, which the hold on capitalized names cannot catch
(docs/06 XIII). A word is shown only when more than half of the releases using it write it in lower case and
never with a capital, or when it is a place on the committed list. Any other word is counted as withheld and
never printed, sent or stored.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import secrets
import unicodedata
import urllib.parse
from collections import defaultdict
from datetime import timedelta

from . import alarm, boilerplate, config, ops, phrases, privacy, readiness, util

PLACES_PATH = config.REPO_ROOT / "pipeline" / "alarm-places.json"
LOG = config.DERIVED / "alarm" / "log.json"
WARM_DAYS = 2 * alarm.CONTINUES_DAYS
SHOWN_WORDS = 5
# Links the counter leaves in because they have no https://.
BARE_LINK = re.compile(r"\b(?:www\.\S+|[\w-]+(?:\.[\w-]+)*\.(?:com|org|gov|net|edu|us|info|tv|co|ly)\b\S*)", re.IGNORECASE)
# Words of a release's address that say what it is and name nobody.
ADDRESS_WORDS = frozenset("statement statements release releases press news media congressman congresswoman "
                          "representative rep senator sen html aspx cfm php".split())
RECEIPTS = config.SYNC_MIN_MEMBERS          # cited releases per party (docs/06 II)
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


def _as_counted(text: str) -> str:
    """The text the counter read: no links, addresses or contact lines, which would clear a name in lower case."""
    for pattern in boilerplate._STRIP_PATTERNS:
        text = pattern.sub(" ", text)
    text = unicodedata.normalize("NFC", BARE_LINK.sub(" ", text)).replace("\u2019", "'")
    return "".join(letter for letter in text if unicodedata.category(letter) != "Cf")    # soft hyphens and the like


def may_show(word: str, statements: list[dict], known: frozenset[str]) -> bool:
    """`statements` are the day's releases that use the word."""
    if privacy.is_suppressed(word):
        return False
    if word in known:
        return True
    if " " in word:                                          # a phrase is no cleaner than its words
        return all(may_show(part, statements, known) for part in word.split(" "))
    # \w is every script's letters, so the tail of an accented name is not a word; # and @ mark a tag, not prose.
    pattern = re.compile(rf"(?<![\w#@\u0300-\u036f]){re.escape(word)}(?![\w\u0300-\u036f])", re.IGNORECASE)
    lower = 0
    for statement in statements:
        forms = [match.group(0) for match in pattern.finditer(_as_counted(statement.get("text") or ""))]
        lower += bool(forms) and all(form == form.lower() for form in forms)
    return 2 * lower > len(statements)


def _address_is_clear(statement: dict, view: View, known: frozenset[str], seen: dict[str, bool]) -> bool:
    """A release's address often spells its headline. Every word of it must be one the page could show, going by
    all of the day's releases that hold the word. `seen` keeps the answers."""
    address = urllib.parse.urlsplit(statement["url"])
    tail = urllib.parse.unquote(address.path.rstrip("/").rsplit("/", 1)[-1] + " " + address.query).lower()
    allowed = ADDRESS_WORDS | set(re.findall(r"\w+", (statement["member"].get("name") or "").lower()))
    for word in re.findall(r"[^\W_]+", tail):
        if word in allowed or not any(letter.isalpha() for letter in word):
            continue
        if word not in seen:
            holding = re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE)
            seen[word] = may_show(word, [s for s in view.today if holding.search(_as_counted(s.get("text") or ""))], known)
        if not seen[word]:
            return False
    return True


def _receipts(words: list[str], view: View, known: frozenset[str]) -> dict[str, list[dict]]:
    """Releases using the new words, most words first, one an office."""
    out: dict[str, list[dict]] = {}
    seen: dict[str, bool] = {}
    for party in config.COMPOSITE_PARTIES:
        ranked = sorted((-len(view.source.words(s) & set(words)), s["id"], s) for s in view.today
                        if s["member"]["party"] == party and s.get("url") and view.source.words(s) & set(words))
        rows: dict[str, dict] = {}
        for _count, _id, s in ranked:
            row = {"member": s["member"].get("name"), "url": s["url"]}
            if len(rows) < RECEIPTS and row["member"] and _office(s) not in rows and _address_is_clear(s, view, known, seen) \
                    and not any(privacy.is_suppressed(value) for value in row.values()) \
                    and not privacy.source_is_masked(s):
                rows[_office(s)] = row
        out[party] = list(rows.values())
    return out


def public_record(record: dict, view: View) -> dict:
    """The part of a verdict that may leave the process: words cleared to show, counts, dates and receipts."""
    known = places()

    def cleared(rows: list[dict]) -> list[dict]:
        out = []
        for row in rows:
            using = [s for s in view.today if row["word"] in view.source.words(s)]
            if may_show(row["word"], using, known):
                out.append({"word": row["word"], "offices": view.source.count_offices(using)})
        return out
    if record["status"] not in ("alarm", "held"):
        return {"day": record["day"], "status": record["status"]}
    new = cleared(record["words"])
    shown = new[:SHOWN_WORDS]
    return {"day": record["day"], "status": record["status"], "method_version": alarm.METHOD_VERSION,
            "offices_released": view.source.count_offices(view.today), "words": shown,
            "new_words": len(record["words"]),
            "new_words_withheld": len(record["words"]) - len(new), "missing_days": record.get("missing_days", []),
            "receipts": _receipts([row["word"] for row in record["words"]], view, known)}


def sentence(record: dict) -> str:
    """Plain facts, no cause and no motive."""
    released = record["offices_released"]
    lines = [f"On {record['day']}, many offices of both parties used the same words, together at least twice as much "
             "as on any of the 28 days before."]
    if record["status"] == "held":
        lines.append(f"This is held, not sounded: {len(record['missing_days'])} of the days it is compared with "
                     "have no data, so the words may not be new.")
    for row in record["words"][:3]:
        lines.append(f"\"{row['word']}\": {row['offices']['D']} of {released['D']} Democratic offices and "
                     f"{row['offices']['R']} of {released['R']} Republican offices that released statements.")
    if not record["words"]:
        lines.append(f"The {record['new_words']} new words are not shown: releases mostly capitalize them, so they "
                     "may be names.")
    return " ".join(lines)


def cleaned(row: dict) -> dict:
    """A logged alarm without anything the privacy list has come to hold since."""
    out = {**row}
    out["words"] = [word for word in row.get("words") or [] if not privacy.is_suppressed(word["word"])]
    out["new_words_withheld"] = row.get("new_words_withheld", 0) + len(row.get("words") or []) - len(out["words"])
    out["receipts"] = {party: [item for item in rows if not any(privacy.is_suppressed(v) for v in item.values())]
                       for party, rows in (row.get("receipts") or {}).items()}
    return out


def masked_links(log: dict, statements) -> frozenset[str]:
    """Addresses the log holds whose release has come to name a masked person since."""
    held = {item.get("url") for row in log.get("alarms") or [] for rows in (row.get("receipts") or {}).values()
            for item in rows} - {None, ""}
    return frozenset(s["url"] for s in statements if s.get("url") in held and privacy.source_is_masked(s)) if held else frozenset()


def update_log(log: dict, verdicts: list[dict], product_day: str, masked: frozenset[str] = frozenset()) -> dict:
    """Add this run's verdicts. An alarm, once sounded, stays; a day no run judged says so. `masked` holds
    addresses that may no longer be linked (`masked_links`)."""
    if masked:
        log = {**log, "alarms": [{**row, "receipts": {
            party: [item for item in rows if item.get("url") not in masked]
            for party, rows in (row.get("receipts") or {}).items()}} for row in log.get("alarms") or []]}
    days = dict(log.get("days") or {})
    alarms = {row["day"]: cleaned(row) for row in log.get("alarms") or []}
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


def _notify(message: str) -> bool:
    """One private notice. ops.ntfy prints when it fails, and the run's log is public, so its output is dropped."""
    if not config.env("NTFY_TOPIC", ""):
        return False
    with contextlib.redirect_stdout(io.StringIO()):
        return any(ops.ntfy("OnScript", message, priority="high").get("sent") for _attempt in range(3))


def _code(nonce: str, day: str, status: str) -> str:
    """Unreadable without the privacy salt, present for every day, and new in every run, so neither one manifest
    nor two side by side say which days sounded."""
    return privacy.keyed_code(f"event-alarm\n{nonce}\n{day}\n{status}")


def on() -> bool:
    return config.feature_on("event_alarm") or config.alarm_notice_enabled()


def run(statements, *, product_day: str, previous: dict | None = None, notify=None, log_path=None) -> dict | None:
    """Judge the days that can still change, and return what the manifest keeps for the next run.

    `previous` is the last collect's manifest. None comes back when both switches are off."""
    if not on():
        return None
    public, private = config.feature_on("event_alarm"), config.alarm_notice_enabled()
    source = Statements(statements)
    before = (previous or {}).get("event_alarm") or {}
    told, nonce = before.get("codes") or {}, secrets.token_hex(8)
    codes, verdicts = {}, []
    for back in range(alarm.LATE_DAYS, -1, -1):
        day = alarm.shift(product_day, -back)
        if source.first_day is None or day <= source.first_day:
            continue
        record, view = judge(source, day)
        verdict = public_record(record, view)
        verdicts.append(verdict)
        codes[day] = _code(nonce, day, verdict["status"])
        if private and verdict["status"] in ("alarm", "held") \
                and told.get(day) != _code(before.get("nonce", ""), day, verdict["status"]):
            if not (notify or _notify)(sentence(verdict)):
                codes[day] = _code(nonce, day, "not delivered")
    if public:
        path = log_path or LOG
        log = util.read_json(path, {}) or {}
        util.write_json(path, update_log(log, verdicts, product_day, masked_links(log, statements)))
    print(f"[alarm] judged {len(verdicts)} day(s)")
    return {"method_version": alarm.METHOD_VERSION, "nonce": nonce, "codes": codes}
