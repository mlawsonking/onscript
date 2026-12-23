"""Replay the event alarm over past days, one source at a time.

  python scripts/alarm/replay.py DATA_DIR LANE tune      # tuning days only: choose T, R and K
  python scripts/alarm/replay.py DATA_DIR LANE test      # the held-back days, at the committed settings

DATA_DIR is the output of extract.py. The judging is pipeline.alarm's own code; this file only loads
counts, picks settings on the tuning days and writes what happened to DATA_DIR. The periods, the grid and
the choice rule are copied from evaluation/alarm/PREREGISTRATION.md and may not change.
"""
from __future__ import annotations

import bisect
import datetime as dt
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
GRID = {"strength": (0.10, 0.125, 0.15, 0.175, 0.20, 0.25, 0.30, 0.35, 0.40),
        "ratio": (2, 3, 4, 5), "uses": (6, 8, 10)}
FLOOR = {"strength": 0.10, "uses": 6}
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

    def __init__(self, corpus: Corpus, offices: alarm.Offices):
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
        # First pass, a day at a time: phrases that reach the floor.
        hot = []
        bounds = np.flatnonzero(np.diff(day_ix[order])) + 1
        for block in np.split(order, bounds):
            for party in range(len(PARTIES)):
                rows = block[party_ix[block] == party]
                if len(rows) < FLOOR["uses"]:
                    continue
                day = names[int(day_ix[block[0]])]
                usual = offices.usual(PARTIES[party], day)
                if usual is None:
                    continue
                need = max(FLOOR["uses"], FLOOR["strength"] * max(usual, offices.on(PARTIES[party], day), 1))
                phrases = np.concatenate([corpus.releases[i][-1] for i in rows])
                owner = np.repeat(units_ix[rows], lengths[rows])
                pairs = np.unique(np.stack([phrases, owner.astype(np.uint64)]), axis=1)
                found, counts = np.unique(pairs[0], return_counts=True)
                hot.append(found[counts >= need - 1e-9])
        self.hot = np.unique(np.concatenate(hot)) if hot else np.array([], dtype=np.uint64)
        # Second pass: the whole history of those phrases.
        keep_phrase, keep_row = [], []
        for index, row in enumerate(corpus.releases):
            spot = np.searchsorted(self.hot, row[-1])
            spot[spot == len(self.hot)] = 0
            good = spot[self.hot[spot] == row[-1]] if len(self.hot) else spot[:0]
            keep_phrase.append(good)
            keep_row.append(np.full(len(good), index))
        phrase = np.concatenate(keep_phrase)
        row = np.concatenate(keep_row)
        key = ((phrase.astype(np.uint64) << np.uint64(41)) | (party_ix[row].astype(np.uint64) << np.uint64(40))
               | (day_ix[row].astype(np.uint64) << np.uint64(26)) | units_ix[row].astype(np.uint64))
        key = np.unique(key)
        cell = key >> np.uint64(26)
        starts = np.flatnonzero(np.concatenate([[True], cell[1:] != cell[:-1]])) if len(cell) else np.array([], int)
        ends = np.append(starts[1:], len(cell))
        self._units = (key & np.uint64((1 << 26) - 1)).astype(np.int64)
        self._counts: dict = defaultdict(dict)
        self._cells: dict = {}
        self._on_day: dict = defaultdict(list)
        cells = cell[starts]
        for value, low, high in zip(cells.tolist(), starts.tolist(), ends.tolist()):
            day, party, phrase_ix = names[value & 0x3FFF], PARTIES[(value >> 14) & 1], value >> 15
            self._counts[phrase_ix, party][day] = high - low
            self._cells[phrase_ix, party, day] = (low, high)
            if high - low >= FLOOR["uses"]:
                self._on_day[day, party].append(phrase_ix)
        self.table: dict = {}
        self.settings: dict | None = None

    def count(self, phrase, day, party) -> int:
        return self._counts.get((phrase, party), {}).get(day, 0)

    def units(self, phrase, day, party) -> set:
        low, high = self._cells.get((phrase, party, day), (0, 0))
        return set(self._units[low:high].tolist())

    def phrases(self, day, party, least):
        rows = self._on_day.get((day, party), [])
        if self.settings is None:
            return [phrase for phrase in rows if self.count(phrase, day, party) >= least]
        # Same answer, faster: leave out what the settings under trial would reject anyway.
        ratio, floor = self.settings["ratio"], self.settings["strength"]
        return [phrase for phrase, count, level, recent, yearly in self._table(day, party)
                if count >= least and level >= floor and level >= ratio * recent and level >= ratio * yearly]

    def _table(self, day, party):
        if (day, party) not in self.table:
            before, earlier = alarm.comparison_days(day, self.offices.first_day)
            usual, on_day, out = self.offices.usual(party, day), self.offices.on(party, day), []
            for phrase in self._on_day.get((day, party), []):
                count = self.count(phrase, day, party)
                level = alarm.strength(count, usual, on_day) if usual else 0
                if level >= FLOOR["strength"]:
                    recent = alarm._highest(self, self.offices, phrase, party, before)[0]
                    if level < 2 * recent:
                        continue
                    out.append((phrase, count, level, recent,
                                alarm._highest(self, self.offices, phrase, party, earlier)[0]))
            self.table[day, party] = out
        return self.table[day, party]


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


def tune(data: Path, lane: str) -> None:
    first, last = PERIODS[lane]["tune"]
    corpus = Corpus(data, lane, last)
    offices = corpus.offices()
    uses = ReplayUses(corpus, offices)
    print(f"{lane}: {len(corpus.releases)} releases, {len(uses.hot)} phrases at the floor", flush=True)
    out = []
    for strength, ratio, least in itertools.product(*GRID.values()):
        settings = {"strength": strength, "ratio": ratio, "uses": least}
        uses.settings = settings
        found = [r for r in run(uses, offices, first, last, settings) if r["status"] == "alarm"]
        out.append({"settings": settings, "months": months(first, last), "alarms": [
            {"day": r["day"], "phrases": {p: r["parties"][p]["qualified"] for p in r["sounding"]}}
            for r in found]})
    phrases = sorted({ph for row in out for a in row["alarms"] for q in a["phrases"].values() for ph in q})
    hashes = {str(ph): str(int(uses.hot[ph])) for ph in phrases}
    (data / f"tune-{lane}.json").write_text(json.dumps({"runs": out, "hashes": hashes}), encoding="utf-8")
    print(f"{lane}: wrote {len(out)} runs, {len(phrases)} phrases", flush=True)


if __name__ == "__main__":
    tune(Path(sys.argv[1]), sys.argv[2])
