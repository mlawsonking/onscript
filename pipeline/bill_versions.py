"""Does a release that prints a bill's number talk about the same law the roll calls were on?

A number can be printed by mistake, and Congress can replace the whole text of a bill with a different law while the
number stays. Either way a release and a vote would stand together about two different laws. Two fixed rules, the
same for every bill, member and party:

1. A release that ties an act's name to the number is left out when that name fits none of the names we know for the
   bill: the titles printed on its roll calls, its official short names, and other names that offices print as the
   same act ("the X Act, also known as the Y Act").
2. A bill is left out whole when its text became a different law, or may have. The signs, any one of which is enough:
   a. two long titles printed on its votes share almost no words;
   b. the other chamber changed the text, and an official short name of the bill fits no title printed on its votes;
   c. two offices tie the number to an act that fits no known name, and either the other chamber changed the text or
      that name is the official name of an act in this Congress;
   d. the other chamber changed the text, we hold no official short name, and fewer than two offices still tie the
      printed name to the number after that change.

Nothing here reads which party wrote a release or how anyone voted.
"""
from __future__ import annotations

import re
from collections import defaultdict
from difflib import SequenceMatcher

from . import bill_mentions

RULE_VERSION = "bill-versions-v3"
MIN_OFFICES = 2                                         # one office can misprint a number; two is a sign about the bill

_WORD = r"(?:[A-Z0-9][\w'\u2019&./\-]*|\([A-Z][A-Za-z\-]+\)|of|and|the|for|to|in|on|a|an|by|or|with|from|its|our|&)"
_PRAISE = r"(?:(?:bipartisan|bicameral|historic|landmark|amended|so-called|newly|renamed|the|a|an|The)\s+)*"
_KNOWN_AS = r"(?:(?:also\s+|now\s+|better\s+|commonly\s+|otherwise\s+)?(?:known\s+as|called|entitled|titled|named|or)\s+)?"
_AFTER = re.compile(rf"^[ \t,:;(\u2013\u2014\-]*{_KNOWN_AS}{_PRAISE}[\"\u201c\u2018']?((?!(?:of|and|the|for|to|in|on|a|an|by|or|with|from)\s){_WORD}"
                    rf"(?:[,;]?[ \t]+{_WORD}){{0,28}}?[,;]?[ \t]+Act)\b")
_ACT_ENDS = re.compile(r"\bAct\b(?:,?\s+(?:of\s+)?(?:FY\s?)?(?:20)?\d\d)?(?:\s+\([A-Z][\w\-. ]*\))?[\"\u201d\u2019',]*"
                       r"(?:\s*[(\[\u2013\u2014\-]\s*|\s+(?:is|was|(?:which|that)\s+is)?\s*(?:designated|numbered)\s+(?:as\s+)?)$")
_NAME_WORDS = re.compile(rf"(?:{_WORD}[,;]?[ \t]+){{1,28}}$")
_SMALL = {"of", "and", "the", "for", "to", "in", "on", "a", "an", "by", "or", "with", "from", "its", "our", "&"}
# Words that nearly every title has. They say nothing about which law it is.
_COMMON = {"act", "acts", "bill", "resolution", "joint", "law", "title", "code", "united", "states", "us", "american", "americans",
           "america", "americas", "national", "federal", "congress", "fiscal", "year", "fy", "purposes", "other", "making", "new", "section", "chapter",
           "amend", "provide", "providing", "certain", "that", "this", "as", "at", "is", "be", "s", "h", "r", "j", "res", "bipartisan"} | _SMALL
_LONG_TITLE = re.compile(r"(?:(?:an?|the)\s+)?(?:(?:original\s+)?(?:bill|act|joint\s+resolution)\s+)?(?:a\s+bill\s+)?(?:to|making|providing|proposing)\b", re.I)
_SAME_ACT = re.compile(r"\b(?:(?:also|commonly|otherwise|often|better|popularly)\s+(?:known\s+as|called|referred\s+to\s+as)|known\s+as|a\.?k\.?a\.?)\b", re.I)
_BETWEEN = re.compile(r"\bconcur|\bhouse message\b|\bamendments? between\b", re.I)


def content_words(name: str) -> set[str]:
    words = re.findall(r"[a-z]+|\d+", re.sub(r"['\u2019]", "", (name or "").lower()))
    return {w[:5] for w in words if w not in _COMMON and not re.fullmatch(r"(?:19|20)?\d\d", w)}


def _short_for(short: str, long: str) -> bool:
    """Is a word in capitals in one name spelled by the first letters of the other, in order? ROTOR, GENIUS."""
    letters = "".join(w[0] for w in re.findall(r"[a-z]+", re.sub(r"['\u2019]", "", (long or "").lower())))
    for word in re.findall(r"\b[A-Z]{3,}\b", short or ""):
        rest = iter(letters)
        if all(c in rest for c in word.lower()):
            return True
    return False


def same_act(one: str, other: str) -> bool:
    """A lenient test on purpose: one shared word of substance is enough. Only names with nothing in common differ."""
    a, b = content_words(one), content_words(other)
    if not a or not b or a & b or _short_for(one, other) or _short_for(other, one):
        return True
    # A slip in spelling is the same name: "Recissions Act" for "Rescissions Act".
    return SequenceMatcher(None, _plain(one), _plain(other)).ratio() >= 0.9


def _plain(name: str) -> str:
    """Lower case, no year, for looking a name up in the official table."""
    return " ".join(w for w in re.findall(r"[a-z0-9]+", re.sub(r"['\u2019]|\([^)]*\)", "", name.lower())) if not re.fullmatch(r"20\d\d", w))


def _name_before(text: str) -> str | None:
    ends = _ACT_ENDS.search(text)
    if not ends:
        return None
    words = _NAME_WORDS.search(text[:ends.start()])
    if not words:
        return None
    parts = words.group(0).split()
    while parts and parts[0].strip(",;").lower() in _SMALL:
        parts = parts[1:]
    return " ".join([*parts, "Act"]) if parts else None


def tied_names(title: str, text: str, bill: str) -> list[tuple[str, ...]]:
    """For each mention of this number, the act names printed next to it, on either side.

    Lists run both ways, "H.R. 1 - X Act, H.R. 2 - Y Act" and "X Act (H.R. 1), Y Act (H.R. 2)", so the name before
    the number can belong to the previous bill. Both sides are kept, and one that fits is enough."""
    out = []
    for value in (title or "", text or ""):
        for match in bill_mentions._BILL.finditer(value) if bill_mentions._QUICK.search(value) else ():
            if bill_mentions._bill_of(match) != bill:
                continue
            name = _name_before(value[max(0, match.start() - 320):match.start()])
            after = _AFTER.match(value[match.end():match.end() + 320])
            # "H.R. 5, H.R. 6 and the X Act" is a list, and "a Congressional Review Act resolution" is not a name
            other = after and not re.search(r"\b(?:H\.?\s?R|S)\.\s?\d", after[1]) and after[1] or None
            names = tuple(" ".join(n.split()) for n in (name, other) if n and "Congressional Review Act" not in n)
            if names:
                out.append(names)
    return out


def names_given(title: str, text: str, bill: str) -> set[str]:
    return {name for names in tied_names(title, text, bill) for name in names}


def new_text_dates(bill: str, rolls: list[dict]) -> list[str]:
    """Days on which a roll call put a different text in place: the second chamber passing the bill as amended, or
    either chamber answering the other with an amendment. A vote taken before such a day was on the older text."""
    home = "senate" if bill.startswith("s") else "house"
    out = set()
    for row in rolls:
        asked = f"{row['question']} {row.get('vote_title') or ''}".lower()
        if (row["chamber"] != home and "as amended" in asked) or ("concur" in asked and re.search(r"with (?:an )?amendment", asked)):
            out.add(row["date"])
    return sorted(out)


def amended_dates(rolls: list[dict]) -> list[str]:
    """Days on which either chamber adopted an amendment to the bill by roll call. An amendment to an amendment is
    not counted: the bill changes when the first one is adopted. A voice vote leaves no roll call and is not seen."""
    return sorted({row["date"] for row in rolls if _adopts_amendment(row)})


def _adopts_amendment(row: dict) -> bool:
    return bool(re.match(r"On (?:Agreeing to )?the Amendment\b", row["question"]) and re.search(r"\bagreed to$", row["result"], re.I)
                and not re.search(r"S\.Amdt\.\s*\d+\s+to\s+S\.Amdt\.", row["question"]))


def _asked(row: dict) -> str:
    return f"{row['question']} {row.get('vote_title') or ''}"


def text_sides(bill: str, rolls: list[dict]) -> list[list[bool | None]]:
    """For each roll call, whether it came after each change of text: True, False, or None when the data cannot say.

    Two votes in one chamber are put in order by their numbers. Across chambers there is only the day, so a vote on
    the day of the other chamber's change is None. An adopted amendment changes the text after its own roll call. A
    passage as amended, or an answer with a further amendment, is itself a vote on the new text. When a chamber votes
    on the other's amendment and no roll call shows that change, its own votes of earlier days were on the older text."""
    home = "senate" if bill.startswith("s") else "house"
    events: list[tuple[int, bool, bool]] = []            # (place, is that vote on the new text, own chamber's votes only)
    for at, row in enumerate(rolls):
        asked, passed = _asked(row).lower(), re.search(r"\b(?:passed|agreed to)$", row["result"], re.I)
        if _adopts_amendment(row):
            events.append((at, False, False))
        elif passed and "cloture" not in asked and ((row["chamber"] != home and "as amended" in asked and "concur" not in asked)
                                                    or ("concur" in asked and re.search(r"with (?:an )?amendment", asked))):
            events.append((at, True, False))

    def after(at: int, event: tuple[int, bool, bool]) -> bool | None:
        place, itself, own_only = event
        vote, change = rolls[at], rolls[place]
        if at == place:
            return itself
        if vote["chamber"] != change["chamber"]:
            return None if own_only or vote["date"] == change["date"] else vote["date"] > change["date"]
        if own_only and vote["date"] == change["date"]:
            return None
        return (vote["session"], vote["number"]) > (change["session"], change["number"])

    for chamber in ("house", "senate"):
        first = next((at for at, row in enumerate(rolls) if row["chamber"] == chamber and _BETWEEN.search(_asked(row))), None)
        if first is not None and not any(rolls[e[0]]["chamber"] != chamber and after(first, e) for e in events):
            events.append((first, True, True))
    return [[after(at, event) for event in events] for at in range(len(rolls))]


def text_relation(sides: list[list[bool | None]], one: int, other: int) -> str | None:
    """"earlier" or "later" when roll call `one` was on an earlier or later text than `other`, else None."""
    pairs = {(a, b) for a, b in zip(sides[one], sides[other]) if a is not None and b is not None and a != b}
    return None if len(pairs) != 1 else "later" if (True, False) in pairs else "earlier"


class Bill:
    """What the official records say about one bill: titles printed on its votes, and how its text moved."""

    def __init__(self, bill: str, rolls: list[dict], table: dict[str, set]):
        self.titles = list(dict.fromkeys(r["title"] for r in rolls if r.get("title") and not r["title"].startswith("No short title")))
        self.long = [t for t in self.titles if _LONG_TITLE.match(t)]
        self.short = [t for t in self.titles if t not in self.long]
        self.table = sorted(table.get(bill) or ())
        home = "senate" if bill.startswith("s") else "house"
        self.moved_on = min((r["date"] for r in rolls if self._changed(r, home)), default=None)
        self.moved = self.moved_on is not None
        self.nicknames: list[str] = []

    @staticmethod
    def _changed(row: dict, home: str) -> bool:
        asked = f"{row['question']} {row.get('vote_title') or ''}"
        return bool(_BETWEEN.search(asked) or (row["chamber"] != home and "as amended" in asked.lower()))

    def fits(self, name: str) -> bool:
        """With only a long title on record and no change by the other chamber, a name we do not know proves nothing."""
        if not self.titles or (not self.short and not self.moved):
            return True
        official = [] if self.moved else self.table      # after a change, a short name may belong to the other version
        return any(same_act(name, known) for known in [*self.titles, *official, *self.nicknames])

    def exact_names(self) -> list[str]:
        """Official short names of the bill as it was voted on, for an exact match in a headline or first paragraph."""
        return [n for n in [*self.short, *([] if self.moved else self.table)] if re.search(r"\bact\b", n, re.I)]

    def official_sign(self) -> str | None:
        """Why the official records alone say, or cannot rule out, that the text became another law."""
        for i, one in enumerate(self.long):
            for other in self.long[:i]:
                a, b = content_words(one), content_words(other)
                if len(a & b) * 4 < len(a | b):
                    return "official_titles_differ"
        if not self.moved:
            return None
        if any(not any(same_act(name, t) for t in self.titles) for name in self.table):
            return "official_names_differ"
        return None if self.table else "text_changed_and_not_settled"


def _nicknames(record: Bill, releases: list[tuple[str, str, str]], names: dict[str, set]) -> list[str]:
    """Names offices print as the same act as a title on the votes: "the X Act, also known as the Y Act"."""
    unknown = {n for n in names if not any(same_act(n, t) for t in record.titles)}
    offices = defaultdict(set)
    for who, title, text in releases:
        for value in (title or "", text or ""):
            for link in _SAME_ACT.finditer(value) if unknown else ():
                left, right = value[max(0, link.start() - 90):link.start()], value[link.end():link.end() + 90]
                for name in unknown:
                    wanted = content_words(name)
                    for here, there in ((left, right), (right, left)):
                        if wanted <= content_words(here) and any(
                                len(content_words(there) & content_words(t)) * 2 > len(content_words(t)) for t in record.short):
                            offices[name].add(who)
    return sorted(name for name, by in offices.items() if len(by) >= MIN_OFFICES)


def review(found: dict[str, dict[str, list]], rolls: list[dict]) -> tuple[dict[str, str], dict[str, dict[str, set]]]:
    """({bill left out whole: why}, {bill: {bioguide: ids of releases that name another act}}).

    `found` is the number match: {bill: {bioguide: [(statement, count)]}}. Bills with a vote and no release are
    judged on the official record alone, so the list does not depend on who wrote a release."""
    table = bill_mentions._names_by_bill()[0]
    official = {_plain(name) for name in bill_mentions._official_names(119)}
    by_bill = defaultdict(list)
    for row in rolls:
        by_bill[row["bill"]].append(row)
    replaced, other = {}, {}
    for bill, mine in by_bill.items():
        record = Bill(bill, mine, table)
        why = record.official_sign()
        releases = [(who, s) for who, items in (found.get(bill) or {}).items() for s, _n in items]
        tied = {(who, s["id"]): tied_names(s.get("title"), s.get("text"), bill) for who, s in releases}
        given = {key: {name for names in mentions for name in names} for key, mentions in tied.items()}
        by_name = defaultdict(set)
        for (who, _id), names in given.items():
            for name in names:
                by_name[name].add(who)
        record.nicknames = _nicknames(record, [(w, s.get("title"), s.get("text")) for w, s in releases], by_name)
        if why == "text_changed_and_not_settled":
            still = {who for who, s in releases if s["published_at"] >= record.moved_on
                     and any(same_act(n, t) for n in given[(who, s["id"])] for t in record.titles)}
            why = None if len(still) >= MIN_OFFICES else why
        by_name = defaultdict(set)                       # now only names of mentions where neither side fits
        for (who, _id), mentions in tied.items():
            for names in mentions:
                if not any(map(record.fits, names)):
                    by_name[names[0]].add(who)
        strange = by_name
        for name in strange if not why else ():
            offices = set().union(*(who for n, who in strange.items() if same_act(n, name)))
            if len(offices) >= MIN_OFFICES and (record.moved or _plain(name) in official):
                why = "offices_name_another_act"
        if why:
            replaced[bill] = why
            continue
        for (who, ident), mentions in tied.items():
            if mentions and not any(record.fits(name) for names in mentions for name in names):
                other.setdefault(bill, defaultdict(set))[who].add(ident)
    return replaced, other
