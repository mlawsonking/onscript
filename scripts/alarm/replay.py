"""Replay the event alarm over past days, one source at a time.

  python scripts/alarm/replay.py DATA_DIR LANE tune      # tuning days only: measure every setting in the grid

The held-back days are run by score.py, at the committed settings.

DATA_DIR is the output of extract.py. The judging is pipeline.alarm's own code; this file only loads
counts, picks settings on the tuning days and writes what happened to DATA_DIR. The periods, the grid and
the choice rule are copied from evaluation/alarm/PREREGISTRATION.md and may not change.
"""
from __future__ import annotations

import bisect
import datetime as dt
import functools
import itertools
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline import alarm, config  # noqa: E402

FIRST = {"scraped": "2020-10-01", "propublica": "2013-01-01"}
PERIODS = {"scraped": {"tune": ("2021-01-03", "2022-12-31"), "test": ("2023-01-03", "2026-12-21")},
           "propublica": {"tune": ("2013-07-01", "2016-12-31"), "test": ("2017-01-03", "2020-12-31")}}
GRID = {"both": (0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50), "weaker": (0.10, 0.15, 0.20, 0.25, 0.30),
        "ratio": (2, 2.5, 3, 4), "words": (1, 3, 5)}
FLOOR = {name: min(values) for name, values in GRID.items()}
PARTIES = config.COMPOSITE_PARTIES


class Corpus:
    """Releases of one source: day, party, office, unit, first collection time, phrase hashes."""

    def __init__(self, data: Path, lane: str, last: str | None = None, *, releases=None):
        self.first = FIRST[lane]
        if releases is None:
            releases = []
            for path in sorted((data / lane).glob("*.npz")):
                if path.stem < self.first[:7] or (last and path.stem > last[:7]):
                    continue
                with np.load(path) as saved:
                    meta, offsets = json.loads(str(saved["meta"])), saved["offsets"]
                    hashes = saved["hashes"]
                for index, row in enumerate(meta):
                    if row[0] >= self.first and (not last or row[0] <= last):
                        releases.append((*row, hashes[offsets[index]:offsets[index + 1]]))
        self.releases = releases

    def filtered(self, keep) -> "Corpus":
        out = object.__new__(Corpus)
        out.first, out.releases = self.first, [row for row in self.releases if keep(row)]
        return out

    def swapped(self) -> "Corpus":
        out = object.__new__(Corpus)
        other = dict(zip(PARTIES, reversed(PARTIES)))
        out.first = self.first
        out.releases = [(row[0], other[row[1]], *row[2:]) for row in self.releases]
        return out

    def offices(self) -> alarm.Offices:
        seen = defaultdict(set)
        for row in self.releases:
            seen[row[1], row[0]].add(row[2])
        active = {party: {} for party in PARTIES}
        for (party, day), found in seen.items():
            active[party][day] = len(found)
        return alarm.Offices(active, self.first)


class ReplayUses:
    """The counts pipeline.alarm asks for, held for every phrase that could qualify at FLOOR."""

    def __init__(self, corpus: Corpus, offices: alarm.Offices, also=()):
        """`also` adds word hashes to follow besides the ones loud enough here."""
        self.offices = offices
        start = dt.date.fromisoformat(corpus.first).toordinal()
        groups = sorted({row[3] for row in corpus.releases})
        unit_of = {unit: index for index, unit in enumerate(groups)}
        self.unit_names = groups
        day_ix = np.array([dt.date.fromisoformat(row[0]).toordinal() - start for row in corpus.releases])
        party_ix = np.array([PARTIES.index(row[1]) for row in corpus.releases])
        units_ix = np.array([unit_of[row[3]] for row in corpus.releases])
        lengths = np.array([len(row[-1]) for row in corpus.releases])
        order = np.argsort(day_ix, kind="stable")
        names = {i: (dt.date.fromordinal(start + i)).isoformat() for i in set(day_ix.tolist())}
        # First pass, a day at a time: words that reach the floor in both parties together.
        hot = []
        bounds = np.flatnonzero(np.diff(day_ix[order])) + 1
        for block in np.split(order, bounds):
            day = names[int(day_ix[block[0]])]
            sides = []
            for party, name in enumerate(PARTIES):
                rows = block[party_ix[block] == party]
                usual = offices.usual(name, day)
                if usual is None or not len(rows):
                    break
                need = FLOOR["weaker"] * max(usual, offices.on(name, day), 1)
                words = np.concatenate([corpus.releases[i][-1] for i in rows])
                owner = np.repeat(units_ix[rows], lengths[rows])
                pairs = np.unique(np.stack([words, owner.astype(np.uint64)]), axis=1)
                found, counts = np.unique(pairs[0], return_counts=True)
                sides.append(found[counts >= need - 1e-9])
            if len(sides) == len(PARTIES):
                hot.append(np.intersect1d(*sides))
        self.hot = np.unique(np.concatenate([*hot, np.array(list(also), dtype=np.uint64)]))
        # Second pass: the whole history of those words.
        keep_word, keep_row = [], []
        for index, row in enumerate(corpus.releases):
            spot = np.searchsorted(self.hot, row[-1])
            spot[spot == len(self.hot)] = 0
            good = spot[self.hot[spot] == row[-1]]
            keep_word.append(good)
            keep_row.append(np.full(len(good), index))
        word = np.concatenate(keep_word)
        row = np.concatenate(keep_row)
        key = ((word.astype(np.uint64) << np.uint64(41)) | (party_ix[row].astype(np.uint64) << np.uint64(40))
               | (day_ix[row].astype(np.uint64) << np.uint64(26)) | units_ix[row].astype(np.uint64))
        key = np.unique(key)
        cell = key >> np.uint64(26)
        starts = np.flatnonzero(np.concatenate([[True], cell[1:] != cell[:-1]]))
        ends = np.append(starts[1:], len(cell))
        self._units = (key & np.uint64((1 << 26) - 1)).astype(np.int64)
        self._cells: dict = {}
        self._on_day: dict = defaultdict(set)
        for value, low, high in zip(cell[starts].tolist(), starts.tolist(), ends.tolist()):
            day, party, word_ix = names[value & 0x3FFF], PARTIES[(value >> 14) & 1], value >> 15
            self._cells[word_ix, party, day] = (low, high)
            self._on_day[day].add(word_ix)
        self.table: dict = {}
        self.settings: dict | None = None

    def count(self, word, day, party) -> int:
        low, high = self._cells.get((word, party, day), (0, 0))
        return high - low

    def units(self, word, day, party) -> set:
        low, high = self._cells.get((word, party, day), (0, 0))
        return set(self._units[low:high].tolist())

    def words(self, day):
        if self.settings is None:
            return sorted(self._on_day.get(day, ()))
        # Same answer, faster: only words loud enough for the lowest setting.
        return self._table(day)

    def _table(self, day):
        if day not in self.table:
            self.table[day] = [word for word in sorted(self._on_day.get(day, ()))
                               if alarm.reaches(self, alarm.level(self, self.offices, word, day), word, day, FLOOR)]
        return self.table[day]


def days_between(first: str, last: str) -> list[str]:
    low, high = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    return [(low + dt.timedelta(days=i)).isoformat() for i in range((high - low).days + 1)]


def run(uses, offices, first: str, last: str, settings: dict, *, warm: int = alarm.CONTINUES_DAYS) -> list[dict]:
    """Judge every day in order. A warm-up of 14 days lets an alarm already under way continue."""
    records, open_alarms = [], []
    for day in days_between(alarm.shift(first, -warm), last):
        record = alarm.judge_day(day, uses, offices, open_alarms, settings)
        if record["status"] in ("alarm", "held"):
            open_alarms = [old for old in open_alarms if old["day"] >= alarm.shift(day, -alarm.CONTINUES_DAYS)]
            open_alarms.append(record)
        if day >= first:
            records.append(record)
    return records


def months(first: str, last: str) -> float:
    return ((dt.date.fromisoformat(last) - dt.date.fromisoformat(first)).days + 1) / 30.4375


def _remember(history):
    seen: dict = {}

    def remembered(uses, offices, word, days):
        key = (word, days[0], days[-1], len(days)) if days else None
        if key not in seen:
            seen[key] = history(uses, offices, word, days)
        return seen[key]
    return remembered


def tune(data: Path, lane: str) -> None:
    first, last = PERIODS[lane]["tune"]
    corpus = Corpus(data, lane, last)
    offices = corpus.offices()
    uses = ReplayUses(corpus, offices)
    alarm.level = functools.cache(alarm.level)          # 420 settings ask the same questions
    alarm.history = _remember(alarm.history)
    print(f"{lane}: {len(corpus.releases)} releases, {len(uses.hot)} words at the floor", flush=True)
    out = []
    for values in itertools.product(*GRID.values()):
        settings = dict(zip(GRID, values))
        uses.settings = settings
        found = [r for r in run(uses, offices, first, last, settings) if r["status"] == "alarm"]
        out.append({"settings": settings, "months": months(first, last), "alarms": [
            {"day": r["day"], "words": [w["word"] for w in r["words"]], "loud": [w["word"] for w in r["loud"]]}
            for r in found]})
    seen = sorted({w for row in out for a in row["alarms"] for w in a["words"] + a["loud"]})
    hashes = {str(word): str(int(uses.hot[word])) for word in seen}
    (data / f"tune-{lane}.json").write_text(json.dumps({"runs": out, "hashes": hashes}), encoding="utf-8")
    print(f"{lane}: wrote {len(out)} runs, {len(seen)} words", flush=True)


if __name__ == "__main__":
    tune(Path(sys.argv[1]), sys.argv[2])
