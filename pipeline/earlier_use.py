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
from functools import lru_cache
from pathlib import Path

from . import build, denominators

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
# Capitalized words a line may use inside a sentence. Any other one may be a person or a place, so it is refused.
_PLAIN_CAPITALS = frozenset("""
    a across alongside among beyond even no on one our separately that the these this today we i
    ai american americans america congress congressional house senate capitol u.s u.s.a united states white
    democrat democrats democratic republican republicans independent independents
    medicare medicaid social security russia russian ukraine ukrainian ukraine-russia cuba cuban china chinese iran
    iranian israel israeli gaza venezuela venezuelan mexico canada europe european nato
    january february march april may june july august september october november december
    monday tuesday wednesday thursday friday saturday sunday
""".split())
_STATES = (
    "alabama alaska arizona arkansas california colorado connecticut delaware florida georgia hawaii idaho illinois indiana "
    "iowa kansas kentucky louisiana maine maryland massachusetts michigan minnesota mississippi missouri montana nebraska "
    "nevada new_hampshire new_jersey new_mexico new_york north_carolina north_dakota ohio oklahoma oregon pennsylvania "
    "rhode_island south_carolina south_dakota tennessee texas utah vermont virginia washington west_virginia wisconsin "
    "wyoming puerto_rico guam american_samoa virgin_islands northern_mariana").replace("_", r"\s+").split(" ")
_PLACE = re.compile(rf"\b(?:{'|'.join(_STATES)})\b", re.IGNORECASE)
# One office named by its role: "a senator", "the gentleman from", "one of our own".
_ONE_OFFICE = re.compile(
    r"\b(?:a|an|one|the|that|single|lone)\s+(?:[\w-]+\s+){0,2}?(?:senator|representative|congress(?:man|woman|member)|lawmaker"
    r"|gentle(?:man|woman|lady)|colleague|delegation|member|office|speaker|leader|whip|chair(?:man|woman)?)\b(?!\s*s\b)"
    r"|\b(?:sen|rep|senator|representative|congress(?:man|woman))\.?\s+[a-z]+|\bone of (?:us|our|them|their)\b", re.IGNORECASE)
_WORD = re.compile(r"[^\W\d_][\w'\u2019.-]*")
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


@lru_cache(maxsize=1)
def _member_names() -> tuple[frozenset, frozenset]:
    """(full names, surnames) of everyone with a term the live counter covers, lower case."""
    full, last = set(), set()
    for row in (denominators.load_roster().get("offices") or {}).values():
        if any((iv.get("end_exclusive") or "9999") > BEFORE for iv in row.get("intervals") or []):
            words = [w for w in (row.get("name") or "").lower().split() if w.strip(".") not in {"jr", "sr", "ii", "iii", "iv"}]
            if len(words) > 1:
                full.add(" ".join(words))
                last.add(words[-1])
    return frozenset(full), frozenset(last)


def names_an_office(text: str, top_phrase: dict | None = None) -> bool:
    """True when prose outside quotation marks, the phrase and the approved clause may name an office: a member,
    a state, one office by its role, or any capitalized word that is not on the plain list. It does not ask what
    the line says about the office, so no wording of origin has to be foreseen. A line refused by mistake falls
    back to the template. It cannot see a surname or a nickname written in lower case."""
    top = top_phrase or {}
    prose = " ".join(_QUOTED.sub(lambda m: " . " if m.group()[-2:-1] in ".!?" else " , ", text or "").split())
    clause = approved_clause(top)
    if clause:
        prose = prose.replace(clause, " , ", 1)
    if top.get("text"):
        prose = re.sub(rf"(?<!\w){re.escape(top['text'])}(?!\w)", " , ", prose, flags=re.IGNORECASE)
    if _PLACE.search(prose) or _ONE_OFFICE.search(prose):
        return True
    full, last = _member_names()
    folded = f" {' '.join(w.group().rstrip('.').lower() for w in _WORD.finditer(prose))} "
    if any(f" {name} " in folded for name in full):
        return True
    for found in _WORD.finditer(prose):
        word = re.sub(r"['\u2019]s$", "", found.group().rstrip("."))
        if not word[0].isupper() or word.lower() in _PLAIN_CAPITALS:
            continue
        before = prose[:found.start()].rstrip()
        if word.lower() in last or (before and before[-1] not in ".!?:"):
            return True
    return False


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
