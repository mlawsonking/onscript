"""Audit B helper: per-day and per-week office counts for fixed phrases, from monthly files.

Independent of pipeline/ and scripts/. A phrase matches a record when its tokens occur as a
contiguous run in the record's text tokens ([a-z0-9']+ over lowercased text). Offices are
distinct member bioguide ids. Used by the great-intensification and self-audit scripts.
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date

TOK = re.compile(r"[a-z0-9']+")


def norm_tokens(text: str) -> str:
    return " " + " ".join(TOK.findall(text.lower())) + " "


def iso_week(d: str) -> str:
    y, w, _ = date(int(d[:4]), int(d[5:7]), int(d[8:10])).isocalendar()
    return f"{y}-W{w:02d}"


def bursts(dates: list[str], gap: int = 14) -> list[list[str]]:
    """Split sorted use dates into runs; a run ends when the phrase goes unused > gap days."""
    out: list[list[str]] = []
    prev = None
    for d in sorted(set(dates)):
        dd = date.fromisoformat(d)
        if prev is None or (dd - prev).days > gap:
            out.append([])
        out[-1].append(d)
        prev = dd
    return out


class PhraseIndex:
    def __init__(self, phrases):
        self.phrases = {p: " " + " ".join(TOK.findall(p.lower())) + " " for p in phrases}
        # hits[phrase] = list of (date, party, bioguide, text_key)
        self.hits = defaultdict(list)

    def add(self, d, party, bg, text):
        nt = norm_tokens(text)
        for p, pat in self.phrases.items():
            if pat in nt:
                self.hits[p].append((d, party, bg, nt))

    def offices_by(self, phrase, keyfn, party=None, exclude=None):
        acc = defaultdict(set)
        for d, p, bg, nt in self.hits[phrase]:
            if party and p != party:
                continue
            if exclude and exclude(d, p, bg, nt):
                continue
            acc[keyfn(d)].add(bg)
        return {k: len(v) for k, v in acc.items()}
