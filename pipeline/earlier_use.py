"""Was a tracked phrase already in use before 2025? The one place that answers it.

The live counter reads releases from 2025-01-01. We hold older ones back to 2001, on a disk the daily run
cannot see. `scripts/build_earlier_use.py` reads them and commits the answer to data/reference/earlier-use.json:
for each phrase, how many older releases carry it and the earliest date among them. Every surface that gives
a first date or names a first office asks this module, so none of them can disagree.

Three answers, never two. A phrase that is not in the file has NOT BEEN CHECKED. That is not the same as "no
earlier use", and no office may be named as first for it (docs/37 rule 4: the safe reading is the default)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from . import build

METHOD_VERSION = "earlier-use-v2"      # v2 reads the text after "###" and reads hyphens as spaces
BEFORE = "2025-01-01"                 # the first day the live counter reads
PATH = Path(__file__).resolve().parents[1] / "data" / "reference" / "earlier-use.json"

HELD, NONE, UNCHECKED = "held", "none", "unchecked"
_CACHE: dict = {}

_DATE = re.compile(r"(?:19|20)\d\d-\d\d-\d\d")

# Any wording that says where a phrase began, or that names an office. Wide on purpose: a line refused by
# mistake falls back to the template, and no published line has used "first" or a "(D-CA)" tag for anything
# else. "First responders" and the like are not claims of origin.
ORIGIN_CLAIM = re.compile(
    r"\bfirst(?:ly)?\b(?!\s+(?:responders?|amendment|lady|family|nations?|step|day|half|quarter|aid|class|grade)\b)"
    r"|\borigin\w*|\bcoin(?:ed|s|age|ing)\b|\bbeg[aiu]n(?:s|ning)?\b|\bstart(?:ed|s|ing)\b|\bdebut\w*|\bpioneer\w*"
    r"|\bearliest\b|\binitial(?:ly)?\b|\btrac(?:ed|es|ing)\b|\bstem(?:s|med|ming)\b|\boriginator\b|\binaugurat\w*"
    r"|\b(?:came|comes|arose|arising|sprang) (?:from|with)\b|\b(?:credited|attributed|owed) to\b|\bsource of\b|\bauthored\b"
    r"|\b(?:introduced|launched|voiced|noted|raised|used|recorded|observed|seen|said|spoken|written|heard|carried|led|"
    r"opened|kicked off|initiated) (?:in our corpus )?(?:by|from)\b(?!\s+(?:at least\s+)?\d)"
    r"|\([DRI]-[A-Z]{2}\)", re.IGNORECASE)
_QUOTED = re.compile(r"[\"\u201c][^\"\u201d]*[\"\u201d]")


def _log(message: str) -> None:
    print(f"::error::[earlier-use] {message}", file=sys.stderr, flush=True)


def table(path=None) -> dict:
    """The committed reference. A file that is missing, damaged or made by another method means nothing has
    been checked. It says so loudly and never raises: the day still publishes, naming no first office."""
    path = Path(path or PATH)
    key = str(path)
    if key not in _CACHE:
        _CACHE[key] = _read(path)
    return _CACHE[key]


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as error:
        _log(f"{path.name} cannot be read ({type(error).__name__}); every phrase counts as not checked")
        return {}
    if not isinstance(data, dict) or not isinstance(data.get("phrases"), dict):
        _log(f"{path.name} does not hold a table of phrases; every phrase counts as not checked")
        return {}
    if data.get("method_version") != METHOD_VERSION or data.get("before") != BEFORE:
        _log(f"{path.name} was made by another method; every phrase counts as not checked")
        return {}
    bad = [slug for slug, row in data["phrases"].items() if _state(row) == UNCHECKED]
    if bad:
        _log(f"{path.name} has {len(bad)} damaged row(s), first {bad[0]!r}; those phrases count as not checked")
    return data


def _state(row) -> str:
    """[0] is none, [N, date] is held, and anything else is not an answer."""
    if not isinstance(row, list) or not row or type(row[0]) is not int:      # bool is an int to isinstance
        return UNCHECKED
    if row == [0]:
        return NONE
    if (len(row) == 2 and row[0] > 0 and isinstance(row[1], str) and _DATE.fullmatch(row[1]) and row[1] < BEFORE):
        return HELD
    return UNCHECKED


def lookup(ngram: str | None, data: dict | None = None) -> dict:
    """{"state": held|none|unchecked, "releases": at least N, "earliest": date found} for one phrase."""
    rows = (table() if data is None else data).get("phrases")
    row = rows.get(build.phrase_slug(ngram)) if ngram and isinstance(rows, dict) else None
    state = _state(row)
    return {"state": state, "releases": {HELD: row[0] if state == HELD else None, NONE: 0}.get(state),
            "earliest": row[1] if state == HELD else None}


def may_name_first_office(ngram: str | None, data: dict | None = None) -> bool:
    """Only a phrase that was checked and found in no older release may carry a first office."""
    return lookup(ngram, data)["state"] == NONE


def export_first_seen(ngram: str | None, first_seen):
    """`first_seen` as a public file may carry it: the date always, an office only when may_name_first_office.
    The keys stay, so a reader's schema does not change. When offices share the first day, none is singled out."""
    if not isinstance(first_seen, dict):
        return first_seen
    out = dict(first_seen)
    named = may_name_first_office(ngram)
    for key in ("bioguide", "statement", "member", "party"):
        if key in out and (not named or out.get("tie")):
            out[key] = None
    if "tie" in out and not named:
        out["tie"] = []
    return out


def held_sentence(found: dict) -> str:
    """"Also used before 2025: at least 212 releases we hold. The earliest we found is dated 2009-03-04." """
    if found.get("state") != HELD:
        return ""
    n = found["releases"]
    return (f"Also used before 2025: at least {n:,} release{'' if n == 1 else 's'} we hold. "
            f"The earliest we found is dated {found['earliest']}.")


def approved_clause(top_phrase: dict | None) -> str:
    """The one wording a line may use to name a first office. Empty when code supplied no office."""
    top = top_phrase or {}
    name, party, state = (top.get(k) for k in ("first_sayer", "first_sayer_party", "first_sayer_state"))
    return f"first recorded in our corpus from {name} ({party}-{state})" if name and party and state else ""


def claims_origin(text: str, top_phrase: dict | None = None) -> bool:
    """True when prose outside quotation marks says where a phrase began, other than in the approved clause.
    The phrase itself is not prose about it, so its own words do not count."""
    prose = " ".join(_QUOTED.sub(" ", text or "").split())
    top = top_phrase or {}
    clause = approved_clause(top)
    if clause:
        prose = prose.replace(clause, " ", 1)
        if top["first_sayer"].casefold() in prose.casefold():
            return True
    if top.get("text"):
        prose = re.sub(rf"(?<!\w){re.escape(top['text'])}(?!\w)", " | ", prose, flags=re.IGNORECASE)
    return bool(ORIGIN_CLAIM.search(prose))
