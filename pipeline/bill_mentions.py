"""Which bills of this Congress does a release name by number? A strict, fixed rule with no model in it.

A bill is named only when its own type and number are printed: H.R. 1234, S. 5, H.J.Res. 31, S.J.Res. 7.
A bill's popular name, a companion bill's number, or a description never counts. When the text gives any sign
that a number belongs to an earlier Congress or to a state legislature, the number is refused for the whole
release, because the same number is used again every two years and a wrong link is worse than a missing one.
A year alone is not such a sign: it is often the year of a law the bill would change.

A bill that is not in the headline or the first paragraph is not what the release is about: see `is_central`.
"""
from __future__ import annotations

import re
from functools import lru_cache

from . import config, util

RULE_VERSION = "bill-mentions-v5"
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
    if _bill_is_older(words):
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


# A dated step on a bill in an earlier year: "In June 2024, she joined them in introducing", never "the law passed in 1993".
_BILL_STEP = re.compile(r"\b(?:re-?)?introduc\w*|\b(?:co-?)?sponsor\w*|\bco-?led\b|\bvot(?:e|ed|ing)\b|\bpassed\s+the\s+(?:House|Senate)\b", re.I)
_LAW_BEFORE = re.compile(r"\b(?:[Ll]aws?|Act|[Ss]tatutes?|[Rr]ules?|[Rr]egulations?|[Pp]rograms?)\b[^.;\n]{0,40}$")
_NOW = re.compile(r"\b(?:today|tonight|this\s+(?:morning|afternoon|evening|week)|yesterday|last\s+night|119th)\b", re.I)


def with_neighbors(text: str, start: int, end: int) -> str:
    """The sentence holding text[start:end], with the one before and the one after."""
    left, right = sentence_span(text, start, end)
    before, after = len(text[:left].rstrip()), right + len(text[right:]) - len(text[right:].lstrip())
    first = sentence_span(text, before - 1, before)[0] if before else left
    last = sentence_span(text, after, after + 1)[1] if after < len(text) else right
    return text[first:last]


def _bill_is_older(words: str) -> bool:
    """Does this sentence say that a bill is from an earlier Congress? A year in an act's name, or the year of a law or
    rule that already exists, says nothing about the bill."""
    for cue in _EARLIER.finditer(words):
        if _CONGRESS_WORDS.search(cue.group(0)):
            return True
        if _BILL_STEP.search(words) and not _LAW_BEFORE.search(words[:cue.start()]):
            return True
    return False


def _older_nearby(text: str, start: int, end: int) -> bool:
    """The same sign in the sentence before or after, unless this sentence says it is about now."""
    left, right = sentence_span(text, start, end)
    if _NOW.search(text[left:right]):
        return False
    near = with_neighbors(text, start, end)
    at = near.find(text[left:right])
    return _bill_is_older(near[:at]) or _bill_is_older(near[at + right - left:])


# --- is the bill what the release is about? ------------------------------------------------------------------------

LIST_SIZE = 3                                            # this many bill numbers in one sentence is a list
_ANY_NUMBER = re.compile(r"\b(?:H\.?\s?R\.?|S\.|[HS]\.?\s?(?:J|Con)\.?\s?Res\.?|[HS]\.?\s?Res\.?)\s*(\d{1,5})\b")
_ENDS_A_SENTENCE = re.compile(r"[.:!?][\"\u201d\u2019')\]]*$")
_CUT_OFF = re.compile(r"(?:\.\s?\.\s?\.|\u2026)[\"\u201d\u2019')\]]*$")
_NOT_BODY = re.compile(r"[\[(]|(?:for immediate release|press release|contact|media contact|photo|caption|image|video)\b"
                       r"|(?:click|watch|read|view|download|listen|find|see)\b.{0,80}\bhere\b", re.I)


def headline(title: str) -> str:
    """The release's own headline: some sites put the whole page in the title field, and only its first part counts."""
    return " ".join(re.split(r"\n\s*\n", (title or "").strip())[0].split())


def first_paragraph(text: str) -> str:
    """The first line that reads as a sentence, past contact lines, dates, captions and subheadings.

    When that line is cut off with dots the page holds teasers for other releases, and there is no body to read."""
    for line in (text or "").split("\n"):
        line = " ".join(line.split())
        if len(line.split()) < 5 or _NOT_BODY.match(line):
            continue
        if _CUT_OFF.search(line):
            return ""
        if _ENDS_A_SENTENCE.search(line) or len(line) > 200:
            return line
    return ""


def _name_spots(name: str, place: str) -> list[re.Match]:
    """Where an exact official name is printed, whatever its spacing and punctuation, with or without its year."""
    words = r"\W+".join(map(re.escape, re.findall(r"\w+", re.sub(r",?\s*(?:of\s+)?20\d\d$", "", name))))
    return list(re.finditer(rf"\b{words}\b", place, re.I)) if words else []


_HOLDS = re.compile(r"\b(?:includ(?:es|ed)|contain(?:s|ed)|incorporat(?:es|ed)|carr(?:ies|ied)|deliver(?:s|ed))\s+"
                    r"(?:(?:the|a|an|my|our|his|her|their|full|entire|text|language|of|bipartisan)\s+)*[\"\u201c\u2018'(]*$", re.I)
# Not "the Y Act, which delivers the X Act as part of": there the Y Act is the one that holds.
_HELD = re.compile(r"^(?:(?!\b(?:includ|contain|incorporates|carr(?:y|ies)|deliver|combin))[^.;\n]){0,60}?\b(?:as\s+part\s+of|(?:included|contained)\s+(?:in|within)|incorporated\s+in(?:to)?|folded\s+into"
                   r"|attached\s+to|added\s+to)\b", re.I)


def inside_another(title: str, text: str, bill: str, names=()) -> bool:
    """Does the release say that this bill, by number or exact official name, is inside another numbered bill?

    "H.R. 9237 delivers the X Act", "the X Act passed as part of the Y Act". The release is then about the same
    subject in the other bill. It reads where the text sits, never what anyone thinks of it."""
    whole = f"{headline(title)}\n{text or ''}"
    numbers = [m for m in _BILL.finditer(whole)]
    if all(_bill_of(m) == bill for m in numbers):
        return False
    spots = [m for m in numbers if _bill_of(m) == bill] + [m for name in names for m in _name_spots(name, whole)]
    for match in spots:
        left, right = sentence_span(whole, match.start(), match.end())
        if _HOLDS.search(whole[left:match.start()]) or _HELD.search(whole[match.end():right]):
            return True
    return False


def is_central(title: str, text: str, bill: str, names=()) -> bool:
    """Is the number, or an exact official short name in `names`, in the headline or the first paragraph? A sentence
    that lists several bills does not count, and nothing further down does."""
    for place in (headline(title), first_paragraph(text)):
        for match in _BILL.finditer(place):
            if _bill_of(match) == bill:
                left, right = sentence_span(place, match.start(), match.end())
                if len(set(_ANY_NUMBER.findall(place[left:right]))) < LIST_SIZE:
                    return True
        for name in names:
            for match in _name_spots(name, place):
                left, right = sentence_span(place, match.start(), match.end())
                if len(set(_ANY_NUMBER.findall(place[left:right]))) < LIST_SIZE:
                    return True
    return False


def _bill_of(match: re.Match) -> str:
    kind = next(k for k, v in match.groupdict().items() if v)
    return f"{kind}{int(next(g for g in reversed(match.groups()) if g and g.isdigit()))}"


def _plainly_current(title: str, text: str, bill: str) -> bool:
    """Does the headline or the first paragraph print the number with no sign of an earlier Congress around it? Then a
    sign further down is about the history of the bill or of another one, not about which bill the release means."""
    return any(_bill_of(m) == bill and not _bill_is_older(with_neighbors(place, m.start(), m.end()))
               for place in (headline(title), first_paragraph(text)) for m in _BILL.finditer(place))


def named_bills(title: str, text: str, day: str, bills: dict[str, str]) -> tuple[set[str], dict[str, str]]:
    """(bills the release names, {bill id: why a printed number was refused}).

    `bills` maps each bill that had a roll call to every official title its roll calls printed; other numbers are
    not looked at. A number refused anywhere in the release is refused for the whole release, unless the only sign is of
    an earlier Congress and the headline or first paragraph prints the number with no such sign."""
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
                "earlier_congress" if _older_nearby(value, match.start(), match.end()) else None)
            if why:
                refused.setdefault(bill, why)
            else:
                found.add(bill)
    for bill in [b for b, why in refused.items() if why == "earlier_congress" and _plainly_current(title, text, b)]:
        del refused[bill]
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
