"""Which bills of this Congress does a release name by number? A strict, fixed rule with no model in it.

A bill is named only when its own type and number are printed: H.R. 1234, S. 5, H.J.Res. 31, S.J.Res. 7.
A bill's popular name, a companion bill's number, or a description never counts. When the text gives any sign
that a number belongs to an earlier Congress or to a state legislature, the number is refused for the whole
release, because the same number is used again every two years and a wrong link is worse than a missing one.
A year before 2025 in the same sentence or the one before or after is such a sign.

A bill that is named only in a list or a background paragraph is not what the release is about: see `is_central`.
"""
from __future__ import annotations

import re
from functools import lru_cache

from . import config, util

RULE_VERSION = "bill-mentions-v2"
FIRST_DAY, LAST_DAY = "2025-01-03", "2027-01-02"       # the 119th Congress, both days included
EARLIER = range(113, 119)                               # Congresses with a committed table of official bill names

_BEFORE = r"(?<![A-Za-z0-9.&'\u2019\-])(?<!U\.\s)(?<!\d\s)(?<!\d\s\s)"
_AFTER = (r"(?!\d)(?!,\d{3})(?!\.\d)(?!\s?%)(?!-\d)(?!(?:st|nd|rd|th|ST|ND|RD|TH)\b)"
          r"(?!\s+(?:million|billion|Street|St\.|Avenue|Ave|Road|Rd|Main|Broadway)\b)")
_NUMBER = r"\s*(?:No\.\s*|#\s*)?([1-9]\d{0,4})"
_FORMS = (
    ("hr", r"H\.?\s?R\s?\.?"),
    ("s", r"S\."),
    ("hjres", r"(?:H\.?\s?J\.?\s?R(?:es|ES)\.?|House\s+Joint\s+Resolution)"),
    ("sjres", r"(?:S\.?\s?J\.?\s?R(?:es|ES)\.?|Senate\s+Joint\s+Resolution)"),
)
_BILL = re.compile("|".join(f"(?P<{kind}>{_BEFORE}{form}{_NUMBER}{_AFTER})" for kind, form in _FORMS))

_QUICK = re.compile(r"[HS]\.?\s?R|S\.\s*(?:No\.\s*|#\s*)?\d|[HS]\.?\s?J|Joint\s+Resolution")

_OLD_YEAR = r"(?:19\d\d|200\d|201\d|202[0-4])"
_MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
_EARLIER = re.compile(
    r"\b(?:10\d|11[0-8])(?:th|st|nd|rd)\b\s*(?:Congress\b|Cong\b|\))"
    r"|\bin\s+the\s+11[0-8]th\b"
    r"|\b(?:one\s+hundred\s+(?:and\s+)?)(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh"
    r"|twelfth|thirteenth|fourteenth|fifteenth|sixteenth|seventeenth|eighteenth)\s+Congress"
    r"|\b(?:last|previous|prior|preceding|past|earlier)\s+(?:session\s+of\s+)?Congress(?:es)?\b"
    r"|\bP(?:ublic|\.)\s*L(?:aw|\.)\s*(?:No\.\s*)?(?:\d{2}|10\d|11[0-8])-\d"
    rf"|\((?:20[01]\d|202[0-3])\s?[-\u2013]\s?{_OLD_YEAR}\)"
    # a dated event of an earlier Congress: "In November 2023, she voted for ...", "passed on May 17, 2023"
    rf"|(?:^|\b(?:[Ii]n|[Oo]n|[Ss]ince|[Dd]uring|[Ll]ate|[Ee]arly))\s*(?:{_MONTH}\s*)?(?:\d{{1,2}},?\s*)?(?:of\s+)?{_OLD_YEAR}\b(?=\s*[,:.;)]|\s+(?:the|as|by|and|to|with|when|but|he|she|I|we|[A-Z]))"
    rf"|\b{_MONTH}\s+\d{{1,2}},\s+{_OLD_YEAR}\b", re.M)
_EVENT = re.compile(r"\b(?:re)?(?:introduc|pass|vot|enact|sign|cosponsor|co-sponsor|co-led|report|sponsor|approv|became|led|join|help)\w*\b", re.I)
_CONGRESS_WORDS = re.compile(r"Congress|Cong\b|11[0-8]th|P(?:ublic|\.)\s*L(?:aw|\.)", re.I)
# "H.R. 7301, the Emergency Housing Protections and Relief Act of 2020", "... Act of 2019 (H.R. 2157"
_NAME = r"(?:[A-Z0-9][\w'\u2019\-&.]*|of|and|the|for|to|in|on|a|by|or|with|from|its|our)"
_OLD_NAME_AFTER = re.compile(rf"^[\s,:;()\u2013\u2014\-\u201c\"]*(?:{_NAME}[\s,]+){{1,18}}?Act\s+of\s+{_OLD_YEAR}\b")
_OLD_NAME_BEFORE = re.compile(rf"\bAct\s+of\s+{_OLD_YEAR}\W{{1,4}}$")
_STATE = re.compile(r"\bGeneral\s+Assembly\b|\b[Ss]tate\s+(?:[Ll]egislat|[Ss]enat|[Hh]ouse\b|[Aa]ssembl|[Rr]epresentative|[Bb]ill)"
                    r"|\bAssembly\s+(?:Bill|Member)|\b[HAS]\.?B\.?\s?\d|\bA\.?\s?\d{2,5}\s*/|\b(?!the\b|The\b)[A-Z]\w+\s+Legislature\b")
_STATE_REACH = 60                                       # characters either side, inside the same sentence

_ABBREVIATION = re.compile(r"(?:\b(?:U\.S|H\.R|H\.J|S\.J|S|H|J|R|[Rr]es|RES|Reps?|Sens?|Drs?|Mrs?|Ms|St|No|Inc|Jr|Sr|Gov|Lt|Gen"
                           r"|Col|Ft|Mt|Dept|Co|Corp|Cong|Pub|Vol|Art|Sec|vs|v|a\.m|p\.m|[A-Z])|\b[A-Z][a-z]{2,5}(?=\.-))\.$")
_STOP = re.compile(r"[.!?][\"\u201d\u2019')]*\s+(?=[\"\u201c\u2018(\[]?[A-Z0-9])|\n+")


def sentence_span(text: str, start: int, end: int) -> tuple[int, int]:
    """The sentence holding text[start:end]. Abbreviations and line breaks are handled; offsets are the original's."""
    left, right = 0, len(text)
    low = max(0, start - 1500)
    for stop in _STOP.finditer(text, low, min(len(text), end + 1500)):
        if stop.group(0)[0] == "." and _ABBREVIATION.search(text, max(low, stop.start() - 12), stop.start() + 1):
            continue
        if stop.end() <= start:
            left = stop.end()
        elif stop.start() >= end - 1:
            right = stop.start() + len(stop.group(0).rstrip())
            break
    return left, right


@lru_cache(maxsize=None)
def _official_names(congress: int) -> dict[str, str]:
    path = config.REFERENCE / "nomenclature" / f"bill-titles-{congress}.json"
    return (util.read_json(path, {}) or {}).get("names") or {}


def _name_words(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


@lru_cache(maxsize=1)
def _names_by_bill() -> tuple[dict[str, set], dict[str, set]]:
    """(official short names of this Congress, of earlier ones), each {bill id: names of 3 words or more}."""
    def invert(congresses):
        out: dict[str, set] = {}
        for congress in congresses:
            for name, bill in _official_names(congress).items():
                if len(name.split()) >= 3:
                    out.setdefault(bill, set()).add(_name_words(name))
        return out
    return invert([119]), invert(EARLIER)


_LEAD = re.compile(r"^(?:(?:the|a|an|entitled|titled|called|known as|named)\s+)+")


def _refusal(bill: str, text: str, start: int, end: int, sentence: tuple[int, int], title: str) -> str | None:
    words = text[sentence[0]:sentence[1]]
    for cue in _EARLIER.finditer(words):
        if _CONGRESS_WORDS.search(cue.group(0)) or _EVENT.search(words):
            return "earlier_congress"
    if _OLD_NAME_AFTER.search(text[end:end + 220]) or _OLD_NAME_BEFORE.search(text[max(0, start - 40):start]):
        return "earlier_name"
    if _STATE.search(text[max(sentence[0], start - _STATE_REACH):min(sentence[1], end + _STATE_REACH)]):
        return "state_bill"
    current, earlier = _names_by_bill()
    after = _LEAD.sub("", _name_words(text[end:end + 200])) + " "
    before = " " + re.sub(r"(?: of)?(?: (?:19|20)\d\d)?(?: (?:previously |first |originally )?introduced as)?$", "",
                          _name_words(text[max(0, start - 200):start]))
    official = f" {_name_words(title)} "
    for name in earlier.get(bill, set()) - current.get(bill, set()):
        if (after.startswith(name + " ") or before.endswith(" " + name)) and f" {name} " not in official:
            return "earlier_name"
    return None


_OLD_YEAR_ANYWHERE = re.compile(r"(?<![\d$.,\-])(?:19\d\d|20[01]\d|202[0-4])(?!\d|,\d|\.\d)"
                                r"|\b(?:\d+|two|three|four|five|six|seven|eight|nine|ten|several|many)\s+years\s+ago\b")
_LAST_YEAR = re.compile(r"\blast\s+year\b", re.I)


def with_neighbors(text: str, start: int, end: int) -> str:
    """The sentence holding text[start:end], with the one before and the one after."""
    left, right = sentence_span(text, start, end)
    before, after = len(text[:left].rstrip()), right + len(text[right:]) - len(text[right:].lstrip())
    first = sentence_span(text, before - 1, before)[0] if before else left
    last = sentence_span(text, after, after + 1)[1] if after < len(text) else right
    return text[first:last]


def _earlier_time(text: str, start: int, end: int, day: str) -> bool:
    near = with_neighbors(text, start, end)
    near = _BILL.sub(" ", near)                          # "H.R. 2024" is a number, not a year
    return bool(_OLD_YEAR_ANYWHERE.search(near) or (day < "2026" and _LAST_YEAR.search(near))
                or any(_CONGRESS_WORDS.search(cue.group(0)) for cue in _EARLIER.finditer(near)))


# --- is the bill what the release is about? ------------------------------------------------------------------------

OPENING = 500                                            # characters of the text that count as its opening
LIST_SIZE = 3                                            # this many bill numbers in one sentence is a list
_ANY_NUMBER = re.compile(r"\b(?:H\.?\s?R\.?|S\.|[HS]\.?\s?(?:J|Con)\.?\s?Res\.?|[HS]\.?\s?Res\.?)\s*(\d{1,5})\b")
_VOTE_WORDS = re.compile(r"\b(?:vot(?:e|ed|es|ing)|pass(?:ed|es|ing|age)?|roll\s?call|cloture|motion\s+to\s+proceed"
                         r"|adopt(?:ed|s|ion)?|approv(?:ed|es|al)|reject(?:ed|s|ion)?|defeat(?:ed|s)?|considers?|consideration|veto(?:ed)?)\b", re.I)
_VOTE_REACH = 160


def _lines_around(text: str, start: int, end: int) -> tuple[str, str, str]:
    left, right = text.rfind("\n", 0, start) + 1, text.find("\n", end)
    right = len(text) if right < 0 else right
    before = text[:left].rstrip()
    return before[before.rfind("\n") + 1:], text[left:right], text[right:].lstrip().split("\n", 1)[0]


def _in_a_list(text: str, start: int, end: int) -> bool:
    left, right = sentence_span(text, start, end)
    if len(set(_ANY_NUMBER.findall(text[left:right]))) >= LIST_SIZE:
        return True
    before, own, after = _lines_around(text, start, end)
    leads = lambda line: bool((m := _ANY_NUMBER.search(line)) and (m.start() <= 6 or len(line) - m.end() <= 6))  # noqa: E731
    return leads(own) and (leads(before) or leads(after))


def is_central(title: str, text: str, bill: str) -> bool:
    """Is the bill's number in the title, in the opening, or in one sentence with voting or passage? Never in a list."""
    title, text = title or "", text or ""
    if any(_bill_of(m) == bill for m in _BILL.finditer(title)) and len(set(_ANY_NUMBER.findall(title))) < LIST_SIZE:
        return True
    for match in _BILL.finditer(text):
        if _bill_of(match) != bill or _in_a_list(text, match.start(), match.end()):
            continue
        if match.start() < OPENING:
            return True
        left, right = sentence_span(text, match.start(), match.end())
        if _VOTE_WORDS.search(text[max(left, match.start() - _VOTE_REACH):min(right, match.end() + _VOTE_REACH)]):
            return True
    return False


def _bill_of(match: re.Match) -> str:
    kind = next(k for k, v in match.groupdict().items() if v)
    return f"{kind}{int(next(g for g in reversed(match.groups()) if g and g.isdigit()))}"


def named_bills(title: str, text: str, day: str, bills: dict[str, str]) -> tuple[set[str], dict[str, str]]:
    """(bills the release names, {bill id: why a printed number was refused}).

    `bills` maps each bill that had a roll call to every official title its roll calls printed; other numbers are
    not looked at. A number refused anywhere in the release is refused for the whole release."""
    if not FIRST_DAY <= (day or "") <= LAST_DAY:
        return set(), {}
    found: set[str] = set()
    refused: dict[str, str] = {}
    for value in (title or "", text or ""):
        for match in _BILL.finditer(value) if _QUICK.search(value) else ():
            bill = _bill_of(match)
            if bill not in bills:
                continue
            sentence = sentence_span(value, match.start(), match.end())
            why = _refusal(bill, value, match.start(), match.end(), sentence, bills[bill]) or (
                "earlier_year" if _earlier_time(value, match.start(), match.end(), day) else None)
            if why:
                refused.setdefault(bill, why)
            else:
                found.add(bill)
    return found - set(refused), refused


def count_numbers(title: str, text: str) -> int:
    """How many different bill numbers the release prints, voted on or not."""
    return len({_bill_of(m) for m in _BILL.finditer(f"{title or ''}\n{text or ''}")})


def label(bill: str) -> str:
    """'hjres31' -> 'H.J.Res. 31'."""
    kind, number = re.fullmatch(r"([a-z]+)(\d+)", bill).groups()
    return {"hr": "H.R.", "s": "S.", "hjres": "H.J.Res.", "sjres": "S.J.Res."}[kind] + f" {number}"


def order_key(bill: str) -> tuple[int, int]:
    kind, number = re.fullmatch(r"([a-z]+)(\d+)", bill).groups()
    return ("hr", "s", "hjres", "sjres").index(kind), int(number)
