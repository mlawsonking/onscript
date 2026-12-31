"""Was a tracked phrase already in use before 2025? The one place that answers it.

The live counter reads releases from 2025-01-01. We hold older ones back to 2001, on a disk the daily run
cannot see. `scripts/build_earlier_use.py` reads them and commits the answer to data/reference/earlier-use.json:
for each phrase, how many older releases carry it and the earliest date among them. Every surface that gives
a first date or names a first office asks this module, so none of them can disagree.

Three answers, never two. A phrase that is not in the file has NOT BEEN CHECKED. That is not the same as "no
earlier use", and no office may be named as first for it (docs/37 rule 4: the safe reading is the default)."""
from __future__ import annotations

import re
from pathlib import Path

from . import build, util

METHOD_VERSION = "earlier-use-v1"
BEFORE = "2025-01-01"                 # the first day the live counter reads
PATH = Path(__file__).resolve().parents[1] / "data" / "reference" / "earlier-use.json"

HELD, NONE, UNCHECKED = "held", "none", "unchecked"
_CACHE: dict = {}

# "first recorded from X" in prose. "First day", "first responders" and the like are not claims of origin.
ORIGIN_CLAIM = re.compile(r"\bfirst\s+(?:recorded|observed|seen|used|said|appear\w*|came|coined|spoken|heard|written)\b"
                          r"|\bcoined\b", re.IGNORECASE)


def table(path=None) -> dict:
    """The committed reference. A missing or unreadable file means nothing has been checked."""
    path = path or PATH
    key = str(path)
    if key not in _CACHE:
        data = util.read_json(path, {}) if path.exists() else {}
        _CACHE[key] = data if isinstance(data, dict) else {}
    return _CACHE[key]


def lookup(ngram: str | None, data: dict | None = None) -> dict:
    """{"state": held|none|unchecked, "releases": N, "earliest": date} for one phrase."""
    rows = (table() if data is None else data).get("phrases") or {}
    row = rows.get(build.phrase_slug(ngram)) if ngram else None
    if not (isinstance(row, list) and row and isinstance(row[0], int)):
        return {"state": UNCHECKED, "releases": None, "earliest": None}
    if row[0] > 0:
        return {"state": HELD, "releases": row[0], "earliest": row[1]}
    return {"state": NONE, "releases": 0, "earliest": None}


def may_name_first_office(ngram: str | None, data: dict | None = None) -> bool:
    """Only a phrase that was checked and found in no older release may carry a first office."""
    return lookup(ngram, data)["state"] == NONE


def held_sentence(found: dict) -> str:
    """"Also used before 2025: 212 releases we hold, the earliest dated 2009-03-04." Empty when none is held."""
    if found.get("state") != HELD:
        return ""
    n = found["releases"]
    if n == 1:
        return f"Also used before 2025: 1 release we hold, dated {found['earliest']}."
    return f"Also used before 2025: {n:,} releases we hold, the earliest dated {found['earliest']}."


def claims_origin(text: str) -> bool:
    """True when prose outside quotation marks says where a phrase was first used."""
    return bool(ORIGIN_CLAIM.search(re.sub(r"[\"“][^\"”]*[\"”]", " ", text or "")))
