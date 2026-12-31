"""One compact record per member: the releases we hold, counted the same way for everyone.

Every member who has held a seat since config.STAGE1_EPOCH gets one JSON file under
data/derived/members/, and `pipeline/member_site.py` renders it. Nothing here reads a party to decide
anything. There is no score, no order by size and no comparison between members: every figure is a count
of the member's own releases, with dated links.

Dark until FEATURES["member_pages"]. `pipeline/deterministic.py` calls `refresh` inside a skip-and-log
wrapper, so a defect here costs these pages and never the day.

WHOSE RELEASE IT IS. Statements arrive after pipeline/attribution.py. This module checks the address
again and credits a release only when its site is listed for that member in the date-effective roster and
is not, on that date, the site of someone else. Anything else is counted as set aside and used nowhere.
The second half matters: Adelita Grijalva took over grijalva.house.gov from Raul Grijalva, and one of
the earlier member's releases is filed under the later one.

WHAT THE TEXT IS. Some sites gave our source a sidebar, an address block or a list of other releases in place
of the release or after it, and the House's site templates came with posts that no office wrote.
`ReleaseTexts` finds them by comparing texts, never by member, and takes the added parts out where it can
detect them. A release with no text left is counted by its headline only, a template post is not counted, and
one release posted twice is counted once. The page gives each number.

FIRST USES are not here. They were built and checked against 617,266 releases back to 2001. With one entry
per release and co-signed letters left out, 123 entries remained for 557 members, and 104 of them were
phrases that two to twenty offices used on one news day. That is not a finding about a person.

CADENCE. A pass runs when the last one is REFRESH_DAYS old, and rewrites a member's file only when something in
it other than its date changed; index.json records the check. When the roster shows that someone took, left or
changed a seat, only the members concerned are written. The pass stops itself after TIME_BUDGET_S and then writes nothing.
"""
from __future__ import annotations

import re
import time
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

from . import attribution, boilerplate, build, config, denominators, eligibility, privacy, util

# Not named *METHOD_VERSION: it identifies a page's shape, not an instrument the fingerprint stamps.
PAGE_REVISION = "member_pages@3"
DIRNAME = "members"
ROSTER_FROM = "2001-01-01"
REFRESH_DAYS = 56

# A phrase counts as repeated when the member's own releases carry it on this many different days. Three
# is the site's standing quorum (three members behind a claim, three offices behind a phrase). Days, not
# releases: an office often posts one announcement several times in a day.
REPEAT_MIN_DAYS = 3
LINKS_PER_PHRASE = 3

# Shared text, judged inside one member's site. The counts fall in two groups with almost nothing between
# them (2026-12-30: once shared paragraphs were taken out, the Neal, Riley and Vindman sites had 124 releases
# with no words left, 4 with 10 to 49 and 613 with 80 or more), so the exact cutoffs decide very few releases.
SHARED_HEADLINES = 5          # a paragraph under this many different headlines is site furniture
OWN_WORDS_MIN = 20            # fewer words than this left, and fewer than were taken out: no text of its own

# A listed item: a whole paragraph that is the headline of another release on the site. Shorter ones could be a
# subheading of the release itself.
ITEM_MIN_WORDS = 5

# One release posted twice: the same text word for word, posted at most this many days apart, under headlines that
# share this part of the longer one's words. Headlines that differ in a number or a month never match, and the
# text has to be about the headline, so a site's sidebar under two similar headlines stays two releases.
REPOST_DAYS = 7
REPOST_ALIKE = 0.75

# Template posts: one headline on this many members' sites, in as many states, over texts that are alike and
# that never name the other sites' members, as a real joint statement would.
TEMPLATE_SITES = 4
TEMPLATE_ALIKE = 0.7
TEMPLATE_MAX_WORDS = 100

# A phrase is shown only when it reads as a whole: in this share of its uses, anywhere in the archive, the next
# word is a function word or punctuation ("access to clean" is always followed by water, air or energy), and
# likewise the word before it.
WHOLE_END = 0.8
WHOLE_START = 0.5
OVERLAP_SHARE = 0.5           # a piece goes when a longer listed phrase is in this share of its releases

TIME_BUDGET_S = 600           # a full pass took about 180 seconds of processor time on 2026-12-31

# Topics left out for everyone. On 2026-12-30, 20 random hits were read for each topic (seed 20261230), and
# a topic is left out when more than a quarter used the listed word in an unrelated sense: labor 9 of 20,
# district funding 9, veterans 6. The next was housing, 5, which stays. The words are published on the page.
EXCLUDED_TOPICS: dict[str, str] = {
    "veterans": "its list has \u201cva\u201d, which releases also write for Virginia.",
    "labor": "its list has \u201cunion\u201d and \u201cstrike\u201d, which also find the State of the Union, "
             "the European Union and military strikes.",
    "district_funding": "its list has \u201cfunding for\u201d and \u201cgrant\u201d, which find any federal "
                        "spending and not only money for a district.",
}

_WORD = re.compile(r"[a-z0-9]+")
_LABEL = "<private-individual"
_SEAT_FIELDS = ("party", "state", "chamber", "district")


# --- the roster -------------------------------------------------------------------------------------
def seats(row: dict, as_of: str) -> list[dict]:
    """Every seat the roster lists that had begun by `as_of`, oldest first. Back-to-back terms in the
    same seat are joined; a change of party, chamber, state or district starts a new line."""
    out: list[dict] = []
    for iv in sorted(row.get("intervals") or [], key=lambda iv: iv.get("start") or ""):
        if (iv.get("start") or "") > as_of:
            continue
        seat = {
            "start": iv.get("start"), "end": iv.get("end_exclusive"),
            "party": config.PARTY_NORMALIZE.get((iv.get("party") or "").strip().lower()),
            "state": iv.get("state"), "chamber": (iv.get("chamber") or "").lower(),
            "district": iv.get("district"),
        }
        last = out[-1] if out else None
        if last and last["end"] and all(last[k] == seat[k] for k in _SEAT_FIELDS) \
                and 0 <= (date.fromisoformat(seat["start"]) - date.fromisoformat(last["end"])).days <= 7:
            last["end"] = seat["end"]          # a new Congress convenes up to a week after the old one ends
        else:
            out.append(seat)
    return out


def members_since_epoch(roster_table: dict, as_of: str) -> dict[str, list[dict]]:
    found = {}
    for bio, row in (roster_table.get("offices") or {}).items():
        held = seats(row, as_of)
        if any((s["end"] or "9999") > config.STAGE1_EPOCH for s in held):
            found[bio] = held
    return found


def shown_seats(own_seats: list[dict]) -> list[dict]:
    """Seats as published. The roster leaves out terms that ended before 2001, so a start it gives before
    then can be the second or a later term of a long service (Grassley: 1999-01-06). Such a start is
    dropped, and the page says only "before 2001", which is true either way."""
    return [{**s, "start": s["start"] if s["start"] >= ROSTER_FROM else None} for s in own_seats]


def official_site(row: dict, as_of: str) -> str:
    """The most recent address the roster lists for a seat that had begun."""
    listed = [(iv["start"], iv["official_url"]) for iv in row.get("intervals") or []
              if iv.get("official_url") and (iv.get("start") or "") <= as_of]
    return max(listed)[1] if listed else ""


_SUFFIX = {"jr", "sr", "ii", "iii", "iv"}
_TWO_WORD_FAMILY = {"leger fernandez"}      # the site name (fernandez.house.gov) does not show the first word


def sort_key(name: str, site: str) -> str:
    """Family name first. The roster gives one display name, so the longest run of closing words that is
    also in the member's own site name is the family name ("vanhollen", "cortezmasto"); failing that, the
    last word. A quoted nickname is not part of it, and neither is the first given name, so after an opening
    initial ("H. Morgan Griffith") the word that follows is skipped too."""
    import unicodedata
    plain = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    plain = re.sub(r'"[^"]*"', " ", plain)
    words = [w for w in re.findall(r"[a-z'-]+", plain) if w not in _SUFFIX]
    if not words:
        return ""
    host = re.sub(r"[^a-z]", "", attribution._host(site).split(".")[0])
    cut = len(words) - (2 if " ".join(words[-2:]) in _TWO_WORD_FAMILY else 1)
    for i in range(2 if len(words[0]) == 1 else 1, len(words) - 1):
        if len(words[i]) > 1 and re.sub(r"[^a-z]", "", "".join(words[i:])) in host:
            cut = i
            break
    return " ".join(words[cut:]) + ", " + " ".join(words[:cut])


# --- whose release ---------------------------------------------------------------------------------
def site_owner_state(bio: str, url: str, day: str, index: dict) -> str:
    """"own", "other" (someone else's official site) or "unlisted" (a site in nobody's roster row)."""
    listed = index["sites"].get(attribution._host(url)) or []
    if not listed:
        return "unlisted"
    if not any(owner == bio for _s, _e, owner, _iv in listed):
        return "other"
    on_day = {owner for start, end, owner, _iv in listed if start <= day < end}
    return "other" if on_day and bio not in on_day else "own"


# --- phrases ---------------------------------------------------------------------------------------
def _fold(phrase: str) -> str:
    return " ".join(boilerplate.fold_token(t) for t in phrase.split())


# "ky-03", "d-calif": pieces of a signature line, which name other members and carry no message.
_SIGNATURE = re.compile(r"\b([a-z]{2}-(\d{1,2}|al)|[dri]-[a-z]+)\b")


def is_number_fragment(phrase: str) -> bool:
    """Too few words once numbers are not counted. Phrases are stored without punctuation, so "$1.4 billion"
    is "1 4 billion", which says nothing on a person's page. The site's own content-word floor, applied again."""
    return boilerplate.is_low_content(" ".join(t for t in phrase.split() if re.search("[a-z]", t)))


# Wording about the release or a bill's progress, job titles, amounts and the calendar. Any office writes it, so it
# says nothing here.
_HOUSEKEEPING = re.compile(
    r"\b(bill|full|legislative|letter) text\b|\btext (of|can)\b|\bcopy of the\b|\b(can|may) be found\b"
    r"|\bis (also )?available\b|\bclick here\b|\bread the\b|\bcase you missed\b|\b(proud|pleased|honored|glad) to\b"
    r"|\bi'm\b|\blook(ing)? forward\b|\b(wrote|concluded|continued)\b|\bintroduc(ed|ing)\b|\bremarks\b"
    r"|\bfollowing\b|\bletter\b|\battention\b|\brequest answers\b|\bthank you\b"
    r"|\bnow heads\b|\bpassed (the|into)\b|\bthis (bill|legislation|important legislation)\b|\bcompanion\b"
    r"|\b(house|senate) floor\b|\binto law\b|\bpresident's desk\b|\bpresident signed\b|\bvoted in favor\b"
    r"|\b(legislation|bill) (is|was|would|now|can)\b|\bsenate (amendment|for|this)\b|\burge the (house|senate|president)\b"
    r"|\bapproval of congress\b|\bmembers? of (the )?(congress|house|senate)\b|\bsupport (for )?this\b"
    r"|\bpresident and ceo\b|\bsenior member\b|\btop (democrat|republican)\b|\bserve as\b|\battorneys general\b"
    r"|\b(dozens|tens|hundreds|thousands|millions|billions|trillions) of (thousands|millions|billions|dollars)\b"
    r"|\bthe best way\b|\bmak(e|es|ing) it (easier|harder)\b|\bvast majority\b|\ban important part\b"
    r"|\b(ago|later)\b|\b(last|next|past|this|earlier this) (\w+ )?(day|week|month|year|decade)s?\b"
    r"|\bend of the (\w+ )?(day|month|year)\b|\byears (to come|ahead)\b|\bsoon as possible\b|\bfirst time\b")
_OPENERS = frozenset("a an the our their his her its my your this these those".split())


def is_whole_wording(phrase: str) -> bool:
    """The part of the wholeness rule that the phrase alone shows: past an opening article or possessive it
    starts on a content word and has the site's floor of content words."""
    tokens = phrase.split()
    while tokens and tokens[0] in _OPENERS:
        tokens = tokens[1:]
    return bool(tokens) and tokens[0] not in boilerplate.STOPWORDS and not boilerplate.is_low_content(" ".join(tokens))


def alphabetical(phrase: str) -> tuple[str, str]:
    """Sort key that skips one opening article."""
    return re.sub(r"^(a|an|the) ", "", phrase), phrase


def phrase_pool(ledger: dict, phrases_dir: Path, as_of: str) -> tuple[dict[str, dict], dict]:
    """{folded phrase: {p, slug}} for every phrase that has a public page, is still in the ledger
    and may be shown as a message today, judged on its own largest day and on `as_of`."""
    pool: dict[str, dict] = {}
    counts = Counter()
    for slug, ngram in sorted(build.existing_phrase_pages(phrases_dir).items()):
        counts["pages"] += 1
        entry = ledger.get(ngram)
        if not entry:
            counts["left_ledger"] += 1
            continue
        if privacy.is_suppressed(ngram) or boilerplate.is_boilerplate_ngram(ngram) \
                or boilerplate.is_low_content(ngram) or boilerplate.is_weak_label(ngram):
            counts["not_a_message"] += 1
            continue
        if _SIGNATURE.search(ngram):
            counts["signature_line"] += 1
            continue
        if is_number_fragment(ngram):
            counts["number_fragment"] += 1
            continue
        if _HOUSEKEEPING.search(_fold(ngram)):
            counts["about_the_release"] += 1
            continue
        if not is_whole_wording(_fold(ngram)):
            counts["not_whole"] += 1
            continue
        daily = entry["daily"]
        peak = min(daily, key=lambda d: (-max(daily[d].get(p, 0) for p in config.ALL_PARTIES), d))
        families = max([daily[peak].get(f"families_{p}", 0) for p in config.ALL_PARTIES])
        if not all(eligibility.classify_phrase(ngram, day=day, family_count=families)["surface_eligible"]
                   for day in (peak, as_of)):
            counts["not_a_message"] += 1
            continue
        # Two pages can differ only by the apostrophe their first source typed. One row, the smaller slug.
        pool.setdefault(_fold(ngram), {"p": ngram, "slug": slug})
    counts["used"] = len(pool)
    return pool, dict(counts)


def phrase_index(phrases) -> dict[tuple, list[tuple]]:
    index: dict[tuple, list[tuple]] = {}
    for phrase in phrases:
        gram = tuple(phrase.split())
        index.setdefault(gram[:config.NGRAM_MIN], []).append(gram)
    return index


_HYPHEN = re.compile("(?<=[A-Za-z0-9])[\u2010-\u2013\u2212](?=[A-Za-z0-9])")


def phrases_in(text: str, index: dict[tuple, list[tuple]], whole: "Wholeness | None" = None) -> set[str]:
    """Which pool phrases this text carries, by the same tokens and sentence breaks as
    boilerplate.contains_gram. With `whole`, also notes what stands on either side of each use."""
    found = set()
    for sentence in boilerplate._SENTENCE_SPLIT.split(boilerplate.clean_text(text)):
        # The one character boilerplate.fold_token can change inside a token, changed once for the sentence.
        # Other hyphens typed inside a word ("cost\u2011of\u2011living") read as the plain one.
        sentence = _HYPHEN.sub("-", boilerplate._DATELINE.sub("", sentence)).lower().replace("\u2019", "'")
        tokens = boilerplate._TOKEN.findall(sentence)
        spans = None
        for i, key in enumerate(zip(tokens, tokens[1:], tokens[2:])):
            for gram in index.get(key, ()):
                end = i + len(gram)
                if tuple(tokens[i:end]) != gram:
                    continue
                phrase = " ".join(gram)
                found.add(phrase)
                if whole is not None:
                    spans = spans or [m.span() for m in boilerplate._TOKEN.finditer(sentence)]
                    whole.uses[phrase] += 1
                    whole.ends[phrase] += (end == len(tokens) or tokens[end] in boilerplate.STOPWORDS
                                           or bool(sentence[spans[end - 1][1]:spans[end][0]].strip()))
                    whole.starts[phrase] += (i == 0 or tokens[i - 1] in boilerplate.STOPWORDS
                                             or bool(sentence[spans[i - 1][1]:spans[i][0]].strip()))
    return found


def fold_overlaps(uses: dict[str, dict[str, str]]) -> list[str]:
    """Merge pieces of one wording. A phrase goes when a longer kept phrase contains it, or runs into it by two
    words or more, and the longer one is in at least OVERLAP_SHARE of its releases. Longest first, then
    alphabetical, so the result does not depend on the order of the input."""
    kept: list[str] = []
    for phrase in sorted(uses, key=lambda p: (-len(p.split()), p)):
        if not any(_overlaps(phrase.split(), longer.split())
                   and len(uses[phrase].keys() & uses[longer].keys()) >= OVERLAP_SHARE * len(uses[phrase])
                   for longer in kept):
            kept.append(phrase)
    return sorted(kept, key=alphabetical)


def _overlaps(short: list[str], long: list[str]) -> bool:
    if f" {' '.join(short)} " in f" {' '.join(long)} ":
        return True
    return any(short[:n] == long[-n:] or short[-n:] == long[:n] for n in range(2, len(short)))


class Wholeness:
    """How each phrase sits in running text, over every release read. Reads no party and no member."""

    def __init__(self):
        self.uses, self.ends, self.starts = Counter(), Counter(), Counter()

    def is_whole(self, phrase: str) -> bool:
        n = self.uses[phrase]
        return bool(n) and self.ends[phrase] >= WHOLE_END * n and self.starts[phrase] >= WHOLE_START * n


# --- what the text is ------------------------------------------------------------------------------
_PARAGRAPH = re.compile(r"\n\s*\n")
_BREAK = "\n.\n"             # ends the sentence, so no phrase runs from one paragraph into the next


def _headline(statement: dict) -> str:
    """The headline as compared: lower case, no punctuation, no plural s ("Newest Member(s) of Congress")."""
    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
                    for w in _WORD.findall((statement.get("title") or "").lower()))


def _plain(text: str) -> str:
    """Words only: no case, punctuation or spacing."""
    return " ".join(_WORD.findall(text.lower().replace("\u2019", "").replace("'", "")))


_MONTH = {"january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"}


def same_headline(a: str, b: str) -> bool:
    """Near-identical: at least REPOST_ALIKE of the longer headline's words are in both, and the words that
    differ hold no digit, no ordinal and no month."""
    one, two = set(_plain(a).split()), set(_plain(b).split())
    differ = one ^ two
    return bool(one & two) and len(one & two) >= REPOST_ALIKE * max(len(one), len(two)) \
        and not any(w in _MONTH or any(c.isdigit() for c in w) for w in differ)


# Line over a list of other releases, and a line of date or section under one of them. Both on plain words.
_LIST_LABEL = re.compile(r"(related|more|read more|see more|see also|recent|latest)"
                         r"( (news|posts?|articles?|releases?|press releases?|content|stories|files))?")
_ITEM_LABEL = re.compile(_LIST_LABEL.pattern + r"|(next article|previous article|next article previous article)"
                         r"|press releases?|press|posted in .*")
_ITEM_DATE = re.compile(r"(posted (on )?)?((mon|tues|wednes|thurs|fri|satur|sun)day )?"
                        r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]* \d{1,2} \d{4}( posted in .*)?"
                        r"|\d{1,2} \d{1,2} \d{2,4}")
_CUT_SHORT = ("...", "\u2026", "[...]", "[\u2026]")            # how a teaser ends


def _title_shaped(paragraph: str) -> bool:
    """A headline we do not hold (from before the archive, or an op-ed): capitalized, one line, no full stop."""
    words = [w for w in re.findall(r"[^\W\d_]+", paragraph) if len(w) > 3]
    return 4 <= len(paragraph.split()) <= 35 and paragraph.rstrip()[-1:] not in ".!?:;,\u201d\"" \
        and "\n" not in paragraph.strip() and sum(w[0].isupper() for w in words) >= 0.7 * max(1, len(words))


def listed_items(paragraphs: list[str], shared: list[bool], title: str, others: dict[str, list[dict]]) -> set[int]:
    """Which paragraphs are other releases listed on the page, by position.

    `others` maps a plain headline to the site's releases under it. When everything after such a headline is
    more of the same (headlines, teasers, dates, labels, site boxes), the list runs to the end and all of it
    goes. Otherwise only the headline and its teaser go."""
    plain = [_plain(p) for p in paragraphs]

    last = len(plain)
    headline = _plain(title)

    def text_of(i: int) -> str:
        return " ".join(_plain(o.get("text") or "") for o in others[plain[i]][:3])

    def cut_short(i: int) -> bool:
        return i < last and paragraphs[i].rstrip().endswith(_CUT_SHORT) and len(plain[i].split()) <= 45

    def dated(i: int) -> bool:
        return i < last and bool(_ITEM_DATE.fullmatch(plain[i]))

    def is_item(i: int) -> bool:
        if plain[i] not in others or plain[i] in headline or headline in plain[i] \
                or all(same_headline(title, o.get("title") or "") for o in others[plain[i]]):
            return False                                        # its own headline, or a part of it
        line = paragraphs[i].strip()
        if line[-1:] in ".:" and not line.endswith(_CUT_SHORT) and not cut_short(i + 1) and not dated(i + 1):
            return False                                        # a sentence, or the opening of what follows
        before, after = (paragraphs[i - 1].rstrip() if i else "."), (paragraphs[i + 1].lstrip() if i + 1 < last else "")
        if (before[-1:].islower() or before[-1:] == ",") and after[:1] and (after[0].islower() or after[0] in ",.;"):
            return False                                        # a link inside the release's own sentence
        body = text_of(i)
        if not i and after and not cut_short(1) and not dated(1) and plain[1] not in others and plain[1] not in body:
            return False                                        # a second headline over the release's own text
        carried = sum(len(plain[j].split()) >= OWN_WORDS_MIN and not shared[j] and not cut_short(j)
                      and plain[j] in body for j in range(i + 1, last))
        return carried < 2                                      # two or more: this release reprints that one

    items = {i for i in range(last) if is_item(i)}

    def teaser(i: int) -> bool:
        return i - 1 in items and (cut_short(i) or (len(plain[i].split()) >= 8 and plain[i] in text_of(i - 1)))

    def light(i: int) -> bool:
        return (i in items or shared[i] or not plain[i] or teaser(i) or cut_short(i) or dated(i)
                or bool(_ITEM_LABEL.fullmatch(plain[i])) or _title_shaped(paragraphs[i])
                or (len(plain[i].split()) <= 35 and (cut_short(i + 1) or dated(i + 1))))

    out: set[int] = set()
    start = last                                                # the closing run of paragraphs that are all light
    while start and light(start - 1):
        start -= 1
    if items and (not start or (0 in items and len(items) >= SHARED_HEADLINES
                                and all(len(words.split()) <= 45 for words in plain))):
        return set(range(last))                                 # the stored text is the site's list and nothing else
    for i in range(start, last):
        if i in items or (_LIST_LABEL.fullmatch(plain[i]) and i + 1 < last and _title_shaped(paragraphs[i + 1])):
            out = set(range(i, last))
            break
    for i in range(last):                                       # under a list's own label, any short line is an item
        if _LIST_LABEL.fullmatch(plain[i]) and any(k > i for k in items) \
                and all(shared[k] or light(k) or len(plain[k].split()) <= 35 for k in range(i + 1, last)):
            out |= set(range(i, last))
            break
    for i in items - out:
        out.add(i)
        if i + 1 < last and (teaser(i + 1) or dated(i + 1)):
            out.add(i + 1)
    return out


class ReleaseTexts:
    """The part of each release's text that belongs to it, for the releases credited to each member."""

    def __init__(self, held: dict[str, list[dict]], offices: dict, members: dict[str, list[dict]], tick=lambda: None):
        self._own: dict[str, str | None] = {}
        self.repost: set[str] = set()                                       # later copies of one release
        self.cut = 0                                                        # releases with listed items taken out
        for bio, mine in held.items():
            tick()
            seen: dict[int, set[str]] = defaultdict(set)                    # a text on this site -> headlines
            split, titles = [], defaultdict(list)
            for s in mine:
                if len(_plain(s.get("title") or "").split()) >= ITEM_MIN_WORDS:
                    titles[_plain(s["title"])].append(s)
            for s in mine:
                raw = [p for p in _PARAGRAPH.split(s.get("text") or "") if p.strip()]
                words = [p.lower().split() for p in raw]
                keys = [hash(" ".join(w)) for w in words]
                body = hash(("body", *keys))
                split.append((s, raw, list(map(len, words)), keys, body))
                headline = _headline(s)
                for key in {body, *keys}:
                    seen[key].add(headline)
            bodies: dict[int, list[dict]] = defaultdict(list)
            for s, *_rest, body in split:
                bodies[body].append(s)
            for s, raw, sizes, keys, body in split:
                shared = [len(seen[key]) >= SHARED_HEADLINES for key in keys]
                listed = listed_items(raw, shared, s.get("title") or "", titles)
                gone = [a or i in listed for i, a in enumerate(shared)]
                taken = sum(n for n, out in zip(sizes, gone) if out)
                left = sum(sizes) - taken
                # One body under two different headlines cannot belong to both.
                clash = len(seen[body]) > 1 and not self._one_release(bodies[body])
                none = clash or not left or (left < OWN_WORDS_MIN and left < taken)
                self._own[s["id"]] = None if none else _BREAK.join(p for p, out in zip(raw, gone) if not out)
                self.cut += bool(listed)
            for posts in bodies.values():
                if len(posts) > 1 and self._own[posts[0]["id"]] is not None and self._one_release(posts):
                    first, *again = sorted(posts, key=lambda s: (s["published_at"], s["url"]))
                    self.repost.update(s["id"] for s in again)
        self.template = self._template_posts(held, offices, members)

    @staticmethod
    def _one_release(posts: list[dict]) -> bool:
        """These posts hold one text word for word. Are they one release, posted again?"""
        days = [date.fromisoformat(s["published_at"]) for s in posts]
        if (max(days) - min(days)).days > REPOST_DAYS:
            return False
        first, text = posts[0].get("title") or "", set(_plain(posts[0].get("text") or "").split())
        subject = {w for w in _plain(first).split() if len(w) > 3}
        return all(same_headline(first, s.get("title") or "") for s in posts[1:]) and 3 * len(subject & text) >= len(subject)

    def own(self, statement: dict) -> str | None:
        """The release's own text, or None when it has none."""
        return self._own[statement["id"]]

    def _template_posts(self, held: dict, offices: dict, members: dict) -> set[str]:
        groups: dict[str, list[tuple[str, dict]]] = defaultdict(list)
        for bio, mine in held.items():
            for s in mine:
                groups[_headline(s)].append((bio, s))
        templates: set[str] = set()
        for headline, posts in groups.items():
            if len({bio for bio, _s in posts}) < TEMPLATE_SITES or not headline:
                continue
            words = {s["id"]: self._words(s) for _bio, s in posts}
            family = {bio: set(_WORD.findall(sort_key(offices[bio].get("name") or "", "").split(",")[0]))
                      for bio, _s in posts}
            state = {bio: members[bio][-1]["state"] for bio, _s in posts}
            sites, states = set(), set()
            for bio, s in posts:
                mine = words[s["id"]]
                alike = {state[other] for other, t in posts if other != bio and mine and words[t["id"]]
                         and len(mine & words[t["id"]]) >= TEMPLATE_ALIKE * min(len(mine), len(words[t["id"]]))
                         and not family[bio] & words[t["id"]]}
                if self._short(s) and len(alike - {state[bio]}) >= 2:
                    sites.add(bio)
                    states.add(state[bio])
            if len(sites) >= TEMPLATE_SITES and len(states) >= TEMPLATE_SITES:
                templates.add(headline)
        # Under a template's headline, or a shorter form of it, a post stays only if it is a full text about it.
        found: set[str] = set()
        for headline, posts in groups.items():
            if headline in templates or (headline.count(" ") >= 3 and any(f" {headline} " in f" {t} " for t in templates)):
                subject = {w for w in headline.split() if len(w) > 3}
                for _bio, s in posts:
                    mine = self._words(s)
                    if self._short(s) or self._own[s["id"]] is None \
                            or 2 * len(subject & mine) <= len(subject):
                        found.add(s["id"])
        return found

    @staticmethod
    def _short(statement: dict) -> bool:
        return len((statement.get("text") or "").split()) < TEMPLATE_MAX_WORDS

    @staticmethod
    def _words(statement: dict) -> set[str]:
        return set(_WORD.findall((statement.get("text") or "").lower()))


# --- topics ----------------------------------------------------------------------------------------
class TopicMatcher:
    """taxonomy_v1.json's words as whole words, each with or without a closing s or es.

    pipeline/silence.py matches the same words as bare substrings, which finds "ai" in "said" and "rent"
    in "current". That is unusable beside one person's name, so this matcher needs whole words."""

    def __init__(self, taxonomy: dict):
        self.topics = [t for t in taxonomy.get("topics") or []
                       if t.get("seeds") and t["id"] not in EXCLUDED_TOPICS]
        self.single: dict[str, set[str]] = defaultdict(set)
        self.multi: list[tuple[str, str]] = []
        for topic in self.topics:
            for seed in topic["seeds"]:
                words = " ".join(_WORD.findall(seed.lower()))
                for form in (words, words + "s", words + "es"):
                    if " " in form:
                        self.multi.append((f" {form} ", topic["id"]))
                    else:
                        self.single[form].add(topic["id"])

    def hits(self, text: str) -> set[str]:
        tokens = _WORD.findall((text or "").lower())
        found = set()
        for token in self.single.keys() & set(tokens):
            found |= self.single[token]
        joined = f" {' '.join(tokens)} "
        for form, topic in self.multi:
            if topic not in found and form in joined:
                found.add(topic)
        return found


# --- links -----------------------------------------------------------------------------------------
class Links:
    """Dated links, with the address held back where the release names a masked private person.

    The same rule as the receipts on phrase pages (privacy.source_is_masked), asked through `redact`,
    whose memory is bounded: this asks about thousands of releases, not a day's few."""

    def __init__(self):
        self._masked: dict[str, bool] = {}

    def masked(self, statement: dict) -> bool:
        sid = statement["id"]
        if sid not in self._masked:
            self._masked[sid] = privacy.WITHHELD_PATH in statement["url"] or any(
                _LABEL in value or privacy.redact(value)[1]
                for value in (statement.get(k) or "" for k in ("url", "title", "text")))
        return self._masked[sid]

    def row(self, statement: dict) -> list:
        return [statement["published_at"], "" if self.masked(statement) else statement["url"]]

    def spread(self, statements: list[dict], count: int = LINKS_PER_PHRASE) -> list[list]:
        """`count` releases on different days: the earliest ones and the latest. A day with nothing
        to link gives way to the nearest free day that has something, when there is one."""
        by_day: dict[str, list[dict]] = defaultdict(list)
        for s in sorted(statements, key=lambda s: (s["published_at"], s["url"])):
            by_day[s["published_at"]].append(s)
        days = sorted(by_day)
        wanted = sorted({*range(min(count - 1, len(days))), len(days) - 1})
        taken, rows = set(wanted), []
        for at in wanted:
            pick = self.linkable(by_day[days[at]])
            if pick is None:
                for other in sorted(set(range(len(days))) - taken, key=lambda i: (abs(i - at), i)):
                    pick = self.linkable(by_day[days[other]])
                    if pick:
                        taken.add(other)
                        break
            rows.append(self.row(pick or by_day[days[at]][0]))
        return sorted(rows)

    def linkable(self, statements: list[dict]) -> dict | None:
        return next((s for s in statements if not self.masked(s)), None)


# --- months ----------------------------------------------------------------------------------------
def month_rows(held: list[dict], own_seats: list[dict], start: str, as_of: str,
               horizon: str | None) -> list[list]:
    """[month, releases, of which joint, seat]. seat: "in" all month, "part", "out", or "unknown" when
    the roster file does not reach the month's end."""
    total, joint = Counter(), Counter()
    for s in held:
        total[s["published_at"][:7]] += 1
        joint[s["published_at"][:7]] += bool(s.get("joint_group"))
    rows = []
    for year, month in util.daterange_months(start, as_of):
        key = f"{year}-{month:02d}"
        first = max(date(year, month, 1), date.fromisoformat(config.STAGE1_EPOCH))
        after = min(date(year + month // 12, month % 12 + 1, 1), date.fromisoformat(as_of) + timedelta(days=1))
        if not horizon or (after - timedelta(days=1)).isoformat() > horizon:
            seat = "unknown"
        else:
            days = sum(max(0, (min(after, date.fromisoformat(s["end"] or "9999-12-31"))
                               - max(first, date.fromisoformat(s["start"]))).days) for s in own_seats)
            seat = "out" if not days else "in" if days >= (after - first).days else "part"
        rows.append([key, total[key], joint[key], seat])
    return rows


# --- the build -------------------------------------------------------------------------------------
def build_records(statements: list[dict], ledger: dict, *, as_of: str, phrases_dir: Path,
                  roster_table: dict | None = None, taxonomy: dict | None = None,
                  budget_s: float | None = None) -> tuple[dict, dict]:
    """(index record, {bioguide: member record}). Pure: reads its arguments and the phrase pages. Raises
    TimeoutError when `budget_s` seconds have passed."""
    stop = time.monotonic() + budget_s if budget_s is not None else None

    def tick():
        if stop is not None and time.monotonic() > stop:
            raise TimeoutError("member pages: time budget spent")
    roster_table = roster_table if roster_table is not None else denominators.load_roster()
    taxonomy = taxonomy if taxonomy is not None else util.read_json(config.TAXONOMY_FILE, {})
    privacy.is_suppressed("establish the gate")          # raises unless the privacy gate is armed
    offices = roster_table.get("offices") or {}
    sites = attribution.build_index(roster_table)
    horizon = denominators.roster_horizon(roster_table)
    members = members_since_epoch(roster_table, as_of)
    pool, pool_counts = phrase_pool(ledger, phrases_dir, as_of)
    index, topics, links, whole = phrase_index(pool), TopicMatcher(taxonomy), Links(), Wholeness()

    window = [s for s in statements if s.get("lane") == 1 and s["published_at"] <= as_of]
    archive_start = min((s["published_at"] for s in window), default=config.STAGE1_EPOCH)
    held: dict[str, list[dict]] = defaultdict(list)
    aside: dict[str, Counter] = defaultdict(Counter)
    unnamed: Counter = Counter()
    for s in window:
        bio, day = (s.get("member") or {}).get("bioguide"), s["published_at"]
        if bio not in members:
            unnamed[attribution._host(s["url"])] += 1
            continue
        state = site_owner_state(bio, s["url"], day, sites)
        if state == "own" and not any(seat["start"] <= day < (seat["end"] or "9999") for seat in members[bio]):
            state = "outside_seat"
        if state == "own":
            held[bio].append(s)
        else:
            aside[bio][state] += 1
    texts = ReleaseTexts(held, offices, members, tick)

    uses: dict[str, dict[str, dict[str, dict]]] = defaultdict(lambda: defaultdict(dict))
    topic_counts: dict[str, Counter] = defaultdict(Counter)
    for bio in list(held):
        tick()
        aside[bio]["template"] = sum(s["id"] in texts.template for s in held[bio])
        held[bio] = [s for s in held[bio] if s["id"] not in texts.template]
        aside[bio]["reposted"] = sum(s["id"] in texts.repost for s in held[bio])
        held[bio] = [s for s in held[bio] if s["id"] not in texts.repost]
        for s in held[bio]:
            if s.get("syndicated"):
                continue
            own = texts.own(s) or ""
            for topic in topics.hits(f"{s.get('title') or ''}\n{own}"):
                topic_counts[bio][topic] += 1
            carried = phrases_in(own, index, whole) if own else ()
            if not s.get("joint_group"):
                for phrase in carried:
                    uses[bio][phrase][s["id"]] = s

    records, unfinished = {}, set()
    for bio, own_seats in members.items():
        tick()
        mine, row = held.get(bio, []), offices[bio]
        repeated = {}
        for phrase, by_id in uses[bio].items():
            if len({s["published_at"] for s in by_id.values()}) >= REPEAT_MIN_DAYS:
                if whole.is_whole(phrase):
                    repeated[phrase] = by_id
                else:
                    unfinished.add(phrase)
        rows = []
        for phrase in fold_overlaps(repeated):
            found = list(repeated[phrase].values())
            days = sorted({s["published_at"] for s in found})
            rows.append({"p": pool[phrase]["p"], "slug": pool[phrase]["slug"], "releases": len(found),
                         "days": len(days), "first": days[0], "last": days[-1], "links": links.spread(found)})
        dates = [s["published_at"] for s in mine]
        records[bio] = {
            "schema_version": 2, "revision": PAGE_REVISION, "as_of": as_of, "bioguide": bio,
            "name": row.get("name"), "sort": sort_key(row.get("name") or "", official_site(row, as_of)),
            "site": official_site(row, as_of), "seats": shown_seats(own_seats), "roster_through": horizon,
            "archive_start": archive_start,
            "held": {
                "total": len(mine), "first": min(dates, default=None), "last": max(dates, default=None),
                "joint": sum(bool(s.get("joint_group")) for s in mine),
                "syndicated": sum(bool(s.get("syndicated")) for s in mine),
                "headline_only": sum(texts.own(s) is None for s in mine),
                **{k: aside[bio][k] for k in ("reposted", "template", "outside_seat")},
                "other_site": aside[bio]["other"], "unlisted_site": aside[bio]["unlisted"],
            },
            "months": month_rows(mine, own_seats, archive_start, as_of, horizon),
            "repeated": rows,
            "topics": [[t["id"], topic_counts[bio][t["id"]]] for t in topics.topics],
        }
    summary = {
        "schema_version": 2, "revision": PAGE_REVISION, "as_of": as_of, "seats_as_of": as_of,
        "archive_start": archive_start, "roster_through": horizon, "repeat_min_days": REPEAT_MIN_DAYS, "refresh_days": REFRESH_DAYS,
        "phrase_pool": {**pool_counts, "repeated_but_not_whole": len(unfinished)},
        "unnamed": {"releases": sum(unnamed.values()), "sites": dict(sorted(unnamed.items()))},
        "topics": [{"id": t["id"], "label": t["label"], "seeds": [x.strip() for x in t["seeds"]]}
                   for t in topics.topics],
        "topics_left_out": [{"id": t["id"], "label": t["label"], "why": EXCLUDED_TOPICS[t["id"]]}
                            for t in taxonomy.get("topics") or [] if t["id"] in EXCLUDED_TOPICS],
        "members": [{"bioguide": bio, "name": r["name"], "sort": r["sort"],
                     **{k: r["seats"][-1][k] for k in ("party", "state", "chamber", "end")}}
                    for bio, r in sorted(records.items(), key=lambda kv: (kv[1]["sort"], kv[0]))],
    }
    return summary, records


# --- cadence and writing ---------------------------------------------------------------------------
def _latest_seats(rows, as_of: str) -> dict[str, tuple]:
    return {bio: (seat["party"], seat["state"], seat["chamber"], (seat["end"] or "9999") <= as_of)
            for bio, seat in rows}


def due(as_of: str, out_dir: Path, roster_table: dict) -> str:
    """"full" when the pages are new or old enough, "seats" when only a seat changed hands, else ""."""
    last = util.read_json(Path(out_dir) / DIRNAME / "index.json", None) or {}
    if last.get("revision") != PAGE_REVISION or not last.get("as_of"):
        return "full"
    if (date.fromisoformat(as_of) - date.fromisoformat(last["as_of"])).days >= REFRESH_DAYS:
        return "full"
    return "seats" if as_of > last["seats_as_of"] and _seat_changes(last, roster_table, as_of) else ""


def _seat_changes(last: dict, roster_table: dict, as_of: str) -> set[str]:
    now = _latest_seats(((bio, held[-1]) for bio, held in members_since_epoch(roster_table, as_of).items()), as_of)
    then = _latest_seats(((m["bioguide"], m) for m in last["members"]), last["seats_as_of"])
    return {bio for bio in now if now[bio] != then.get(bio)}


def refresh(statements: list[dict], ledger: dict, *, as_of: str, out_dir: Path, force: bool = False,
            roster_table: dict | None = None, budget_s: float | None = TIME_BUDGET_S) -> dict:
    """Rebuild the member records when a refresh is due. Everything is computed before the first write, and a
    file whose content did not change keeps its bytes and its earlier date. When only a seat changed, only
    the members concerned are written: rewriting everyone each time would cost the repository far more."""
    out_dir = Path(out_dir)
    roster_table = roster_table if roster_table is not None else denominators.load_roster()
    kind = "full" if force else due(as_of, out_dir, roster_table)
    if not kind:
        return {"due": ""}
    summary, records = build_records(statements, ledger, as_of=as_of, phrases_dir=out_dir / "phrases",
                                     roster_table=roster_table, budget_s=budget_s)
    if not records:
        return {"due": kind, "members": 0, "written": 0}          # no roster: keep what is there
    index_file = out_dir / DIRNAME / "index.json"
    concerned = set(records)
    if kind == "seats":
        last = util.read_json(index_file, {})
        concerned = _seat_changes(last, roster_table, as_of)
        summary = {**last, "members": summary["members"], "seats_as_of": as_of, "roster_through": summary["roster_through"]}
    written = 0
    for bio in sorted(concerned):
        path = out_dir / DIRNAME / f"{bio}.json"
        prior = util.read_json(path, None)
        if isinstance(prior, dict) and {**prior, "as_of": as_of} == records[bio]:
            continue
        util.write_json(path, records[bio], indent=None)
        written += 1
    util.write_json(index_file, summary, indent=None)
    return {"due": kind, "members": len(records), "written": written}
