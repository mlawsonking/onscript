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

CADENCE. A full pass reads every release and most files change in an ordinary week (3 to 4 MiB of packed
history, measured 2026-12-30, in a repository of about 100), so it runs when the last one is REFRESH_DAYS
old, or as soon as the roster shows that someone took, left or changed a seat. A member's file is rewritten only when something in it other than its date changed; index.json records the check.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

from . import attribution, boilerplate, build, config, denominators, eligibility, privacy, util

# Not named *METHOD_VERSION: it identifies a page's shape, not an instrument the fingerprint stamps.
PAGE_REVISION = "member_pages@1"
DIRNAME = "members"
ROSTER_FROM = "2001-01-01"
REFRESH_DAYS = 28

# A phrase counts as repeated when the member's own releases carry it on this many different days. Three
# is the site's standing quorum (three members behind a claim, three offices behind a phrase). Days, not
# releases: an office often posts one announcement several times in a day.
REPEAT_MIN_DAYS = 3
LINKS_PER_PHRASE = 3

# The daily store starts here, but 83 percent of the tracked phrases are in older releases we also hold (2001 on,
# docs/43 row 2), so a first use counts only when none of those has the phrase either. They are too large for
# the daily run: scripts/member_prior_use.py reads them and writes this file. A phrase not in it is never
# shown as a first use.
ARCHIVE_START = "2025-01-01"
PRIOR_USE_FILE = config.REFERENCE / "phrase-use-before-2025.json"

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


def alphabetical(phrase: str) -> tuple[str, str]:
    """Sort key that skips one opening article."""
    return re.sub(r"^(a|an|the) ", "", phrase), phrase


def phrase_pool(ledger: dict, phrases_dir: Path, as_of: str) -> tuple[dict[str, dict], dict]:
    """{folded phrase: {p, slug, first}} for every phrase that has a public page, is still in the ledger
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
        daily = entry["daily"]
        peak = min(daily, key=lambda d: (-max(daily[d].get(p, 0) for p in config.ALL_PARTIES), d))
        families = max([daily[peak].get(f"families_{p}", 0) for p in config.ALL_PARTIES])
        if not all(eligibility.classify_phrase(ngram, day=day, family_count=families)["surface_eligible"]
                   for day in (peak, as_of)):
            counts["not_a_message"] += 1
            continue
        first = entry.get("first_seen") or {}
        row = {"p": ngram, "slug": slug, "first": first.get("date") or ""}
        # Two pages can differ only by the apostrophe their first source typed. One row, the page with the
        # earlier ledger date, then the smaller slug.
        kept = pool.get(_fold(ngram))
        if kept is None or (row["first"], row["slug"]) < (kept["first"], kept["slug"]):
            pool[_fold(ngram)] = row
    counts["used"] = len(pool)
    return pool, dict(counts)


def phrase_index(phrases) -> dict[tuple, list[tuple]]:
    index: dict[tuple, list[tuple]] = {}
    for phrase in phrases:
        gram = tuple(phrase.split())
        index.setdefault(gram[:config.NGRAM_MIN], []).append(gram)
    return index


def phrases_in(text: str, index: dict[tuple, list[tuple]]) -> set[str]:
    """Which pool phrases this text carries, by the same tokens and sentence breaks as
    boilerplate.contains_gram."""
    found = set()
    for tokens in boilerplate.sentences(text):
        tokens = [boilerplate.fold_token(t) for t in tokens]
        for i, key in enumerate(zip(tokens, tokens[1:], tokens[2:])):
            for gram in index.get(key, ()):
                if tuple(tokens[i:i + len(gram)]) == gram:
                    found.add(" ".join(gram))
    return found


_CLOSING = re.compile(r"#\s*#\s*#")


class HyphenBlind:
    """Phrases a text carries when a hyphen counts as a space.

    The tokenizer keeps "cost-shift" as one word, so "benefit cost shift" looked new on 2026-11-24 although
    a release of 2026-05-21 had "benefit cost-shift". Only the first-use check reads text this way: a claim
    to be first has to survive the other spelling. Counts of repeats keep the site's one spelling."""

    def __init__(self, phrases):
        self.spelled = {" ".join(self._split(p.split())): p for p in phrases}
        self.every = phrase_index(self.spelled)
        self.hyphenated = phrase_index(k for k, p in self.spelled.items() if "-" in p)

    @staticmethod
    def _split(tokens) -> list[str]:
        return [part for token in tokens for part in token.split("-")]

    def _in(self, text: str, always: bool) -> set[str]:
        found = set()
        for tokens in boilerplate.sentences(text):
            index = self.every if always or any("-" in t for t in tokens) else self.hyphenated
            if index:
                tokens = self._split(boilerplate.fold_token(t) for t in tokens)
                for i, key in enumerate(zip(tokens, tokens[1:], tokens[2:])):
                    found.update(self.spelled[" ".join(gram)] for gram in index.get(key, ())
                                 if tuple(tokens[i:i + len(gram)]) == gram)
        return found

    def extra(self, release: dict) -> set[str]:
        """What a plain reading of the release's text can miss: the other spelling, the headline, and what
        follows a closing ###."""
        body, *after = _CLOSING.split(release.get("text") or "")
        return self._in(body, False).union(self._in(release.get("title") or "", True),
                                           *(self._in(part, True) for part in after))

    def carried(self, release: dict) -> set[str]:
        """Every phrase the release has anywhere, in either spelling."""
        body, *_after = _CLOSING.split(release.get("text") or "")
        return self._in(body, True) | self.extra(release)


def fold_contained(uses: dict[str, dict[str, str]]) -> list[str]:
    """Drop a phrase when a longer listed phrase contains it word for word and the member's releases
    that carry the two are exactly the same ones. Alphabetical, past an opening article."""
    by_releases: dict[frozenset, list[str]] = defaultdict(list)
    for phrase, releases in uses.items():
        by_releases[frozenset(releases)].append(phrase)
    kept = []
    for group in by_releases.values():
        kept += [p for p in group if not any(q != p and f" {p} " in f" {q} " for q in group)]
    return sorted(kept, key=alphabetical)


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
        """`count` releases on different days: the earliest ones and the latest. Only the latest moves as
        releases arrive, so a rewrite adds few new addresses to the repository. A day with nothing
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
                  prior: dict | None = None) -> tuple[dict, dict]:
    """(index record, {bioguide: member record}). Pure: reads its arguments and the phrase pages."""
    roster_table = roster_table if roster_table is not None else denominators.load_roster()
    taxonomy = taxonomy if taxonomy is not None else util.read_json(config.TAXONOMY_FILE, {})
    prior = prior if prior is not None else util.read_json(PRIOR_USE_FILE, None) or {}
    privacy.is_suppressed("establish the gate")          # raises unless the privacy gate is armed
    offices = roster_table.get("offices") or {}
    sites = attribution.build_index(roster_table)
    horizon = denominators.roster_horizon(roster_table)
    members = members_since_epoch(roster_table, as_of)
    pool, pool_counts = phrase_pool(ledger, phrases_dir, as_of)
    index, topics, links = phrase_index(pool), TopicMatcher(taxonomy), Links()
    either_spelling = HyphenBlind(pool)

    window = [s for s in statements if s.get("lane") == 1 and s["published_at"] <= as_of]
    archive_start = min((s["published_at"] for s in window), default=config.STAGE1_EPOCH)
    held: dict[str, list[dict]] = defaultdict(list)
    aside: dict[str, Counter] = defaultdict(Counter)
    unnamed: Counter = Counter()
    uses: dict[str, dict[str, dict[str, dict]]] = defaultdict(lambda: defaultdict(dict))
    topic_counts: dict[str, Counter] = defaultdict(Counter)
    first: dict[str, tuple[str, list]] = {}

    for s in window:
        bio, day = (s.get("member") or {}).get("bioguide"), s["published_at"]
        state = site_owner_state(bio, s["url"], day, sites) if bio in members else "unlisted"
        owner = bio if state == "own" else None
        if owner:
            held[owner].append(s)
        elif bio in members:
            aside[bio][state] += 1
        else:
            unnamed[attribution._host(s["url"])] += 1
        carried = phrases_in(s.get("text") or "", index)
        for phrase in carried | either_spelling.extra(s):
            # Every release is evidence against a first use, whoever published it.
            seen = first.get(phrase)
            if seen is None or day < seen[0]:
                first[phrase] = (day, [(owner, s)])
            elif day == seen[0]:
                seen[1].append((owner, s))
        if owner and not s.get("syndicated"):
            for topic in topics.hits(f"{s.get('title') or ''}\n{s.get('text') or ''}"):
                topic_counts[owner][topic] += 1
            if not s.get("joint_group"):
                for phrase in carried:
                    uses[owner][phrase][s["id"]] = s

    firsts, checked = _first_uses(pool, first, links, prior)
    records = {}
    for bio, own_seats in members.items():
        mine, row = held[bio], offices[bio]
        months = month_rows(mine, own_seats, archive_start, as_of, horizon)
        repeated = {p: by_id for p, by_id in uses[bio].items()
                    if len({s["published_at"] for s in by_id.values()}) >= REPEAT_MIN_DAYS}
        rows = []
        for phrase in fold_contained(repeated):
            found = list(repeated[phrase].values())
            days = sorted({s["published_at"] for s in found})
            rows.append({"p": pool[phrase]["p"], "slug": pool[phrase]["slug"], "releases": len(found),
                         "days": len(days), "first": days[0], "last": days[-1], "links": links.spread(found)})
        dates = [s["published_at"] for s in mine]
        records[bio] = {
            "schema_version": 1, "revision": PAGE_REVISION, "as_of": as_of, "bioguide": bio,
            "name": row.get("name"), "sort": sort_key(row.get("name") or "", official_site(row, as_of)),
            "site": official_site(row, as_of), "seats": shown_seats(own_seats), "roster_through": horizon,
            "archive_start": archive_start,
            "held": {
                "total": len(mine), "first": min(dates, default=None), "last": max(dates, default=None),
                "joint": sum(bool(s.get("joint_group")) for s in mine),
                "syndicated": sum(bool(s.get("syndicated")) for s in mine),
                "own_words": sum(not s.get("joint_group") and not s.get("syndicated") for s in mine),
                "outside_seat": sum(not any(seat["start"] <= d < (seat["end"] or "9999") for seat in own_seats)
                                    for d in dates),
                "other_site": aside[bio]["other"], "unlisted_site": aside[bio]["unlisted"],
            },
            "months": months,
            "repeated": rows,
            "firsts": firsts.get(bio, []),
            "topics": [[t["id"], topic_counts[bio][t["id"]]] for t in topics.topics],
        }
    summary = {
        "schema_version": 1, "revision": PAGE_REVISION, "as_of": as_of, "archive_start": archive_start,
        "roster_through": horizon, "repeat_min_days": REPEAT_MIN_DAYS, "refresh_days": REFRESH_DAYS,
        "phrase_pool": pool_counts, "first_uses": checked, "prior_use": {k: prior.get(k) for k in ("before", "releases", "by_year")},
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


def _first_uses(pool: dict, first: dict, links: Links, prior: dict) -> tuple[dict[str, list], dict]:
    """First-use rows per member, each checked against the full text of every release held.

    A row is dropped when an earlier release carries the phrase than the date its own page prints, or when
    a release on that first day has no confirmed member or is a reprint: then nobody can be named as
    first. It is dropped too when an older release has it, whoever published that one, or when the phrase was
    never checked against the older releases (PRIOR_USE_FILE). The offices come from the text, not from the ledger, which skips a use beside a possible name."""
    rows: dict[str, list] = defaultdict(list)
    counts = Counter(phrases=len(pool))
    for phrase, meta in sorted(pool.items()):
        older = (prior.get("phrases") or {}).get(phrase)
        if older is None:
            counts["not_checked_in_older_releases"] += 1
            continue
        if older:
            counts["in_an_older_release"] += 1
            continue
        if phrase not in first:
            counts["not_found"] += 1
            continue
        day, found = first[phrase]
        if day != meta["first"]:
            counts["date_disagrees"] += 1
            continue
        if any(owner is None or s.get("syndicated") for owner, s in found):
            counts["source_unclear"] += 1
            continue
        by_owner: dict[str, list[dict]] = defaultdict(list)
        for owner, s in found:
            by_owner[owner].append(s)
        counts["kept"] += 1
        counts["shared_first_day"] += len(by_owner) > 1
        for owner, own in by_owner.items():
            own.sort(key=lambda s: s["url"])
            pick = links.linkable(own) or own[0]
            rows[owner].append({"p": meta["p"], "slug": meta["slug"], "offices": len(by_owner),
                                "joint": bool(pick.get("joint_group")), "link": links.row(pick)})
    for own in rows.values():
        own.sort(key=lambda r: (r["link"][0], r["p"]))
    return dict(rows), dict(sorted(counts.items()))


# --- cadence and writing ---------------------------------------------------------------------------
def _latest_seats(rows, as_of: str) -> dict[str, tuple]:
    return {bio: (seat["party"], seat["state"], seat["chamber"], (seat["end"] or "9999") <= as_of)
            for bio, seat in rows}


def due(as_of: str, out_dir: Path, roster_table: dict) -> bool:
    last = util.read_json(Path(out_dir) / DIRNAME / "index.json", None) or {}
    if last.get("revision") != PAGE_REVISION or not last.get("as_of"):
        return True
    if (date.fromisoformat(as_of) - date.fromisoformat(last["as_of"])).days >= REFRESH_DAYS:
        return True
    now = {bio: held[-1] for bio, held in members_since_epoch(roster_table, as_of).items()}
    return as_of > last["as_of"] and _latest_seats(now.items(), as_of) != _latest_seats(
        ((m["bioguide"], m) for m in last["members"]), last["as_of"])


def refresh(statements: list[dict], ledger: dict, *, as_of: str, out_dir: Path, force: bool = False,
            roster_table: dict | None = None) -> dict:
    """Rebuild every member record when a refresh is due. Everything is computed before the first write,
    and a file whose content did not change keeps its bytes and its earlier date."""
    out_dir = Path(out_dir)
    roster_table = roster_table if roster_table is not None else denominators.load_roster()
    if not force and not due(as_of, out_dir, roster_table):
        return {"due": False}
    summary, records = build_records(statements, ledger, as_of=as_of, phrases_dir=out_dir / "phrases",
                                     roster_table=roster_table)
    if not records:
        return {"due": True, "members": 0, "written": 0}          # no roster: keep what is there
    written = 0
    for bio, record in records.items():
        path = out_dir / DIRNAME / f"{bio}.json"
        prior = util.read_json(path, None)
        if isinstance(prior, dict) and {**prior, "as_of": as_of} == record:
            continue
        util.write_json(path, record, indent=None)
        written += 1
    util.write_json(out_dir / DIRNAME / "index.json", summary, indent=None)
    return {"due": True, "members": len(records), "written": written}
