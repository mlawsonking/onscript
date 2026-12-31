"""Words beside votes: the official roll calls on a bill, next to each member's own releases that print its number.

Two records and no verdict. Nothing here says what a member thinks of a bill, compares a release with a vote,
or counts agreement. The builder writes one JSON file per bill under data/derived/votes/, only when
FEATURES["words_beside_votes"] is on, and only files whose content changed. It reads committed roll calls
(pipeline/roll_calls.py) and never touches the network; `collect_new` is the separate, bounded network step.
"""
from __future__ import annotations

import re
import time
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from . import attribution, bill_mentions, bill_versions, config, denominators, document_families, privacy, roll_calls, util

METHOD_NOTE = "words-beside-votes-v6"
FOLDER = "votes"
WINDOW_DAYS = 7                                          # chosen once, before counting: evaluation/votes/window.json
RULES = f"{bill_mentions.RULE_VERSION}+{bill_versions.RULE_VERSION}"


# --- whose release is it ---------------------------------------------------------------------------

def own_release(statement: dict, index: dict) -> str | None:
    """The bioguide id of the member whose own official site carries this release, or None.

    The upstream label is corrected first (pipeline/attribution.py). The address must then be on a site the
    roster lists for that member. A site listed for more than one member over time counts only when this member
    is the one listed on the release date. A party leadership site belongs to no member and never counts."""
    member, url, day = statement.get("member") or {}, statement.get("url"), statement.get("published_at") or ""
    fixed = attribution.correct(member.get("bioguide"), url, day, index=index)
    who = (fixed or member).get("bioguide")
    listed = index["sites"].get(attribution._host(url)) or []
    if not who or not listed:
        return None
    if {owner for _s, _e, owner, _iv in listed} != {who}:
        if {owner for start, end, owner, _iv in listed if start <= day < end} != {who}:
            return None
    return who


_BYLINE = re.compile(r"\s*By[ \t]+([A-Z][^\n]{1,110})(?:\n|$)")
_DAY = r"(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day"
_STATION = re.compile(r"[^\n]{0,60}\((?:AP|CNN|Reuters|WOLF|[A-Z]{2,4} News|[KW][A-Z]{2,3}(?:[-/ ]?TV)?)\)\s*[-\u2013\u2014]")
_CUT_SHORT = re.compile(r"\n\s*(?:\.\s?\.\s?\.|\u2026)\s*$")
_FROM_A_RELEASE = re.compile(r"\baccording to (?:a|the) (?:news|press) release\b", re.I)
_DATELINE = re.compile(r"\(?[A-Z][A-Za-z.,' \-]{2,45}\)?\s?(?:[-\u2013\u2014:]|\u2015)")
_LOCAL_DATELINE = re.compile(r"(?!WASHINGTON)[A-Z][A-Z ,\-]+[A-Z.] ?[\u2013\u2014-]")
_OPENING = 600
# "The Lakewood Scoop article on ...", "Op-Ed: ...". Not "Article I", "articles of impeachment" or "the story of".
_SAYS_ARTICLE = re.compile(r"\b(?:news\s+)?article\b(?!\s+(?:[IVX]+|\d+|one|two|three|five)\b)|\bop[- ]?eds?\b|\bopinion\s+(?:piece|column)\b"
                           r"|\b(?:guest|weekly|newspaper)?\s*column\b(?=\s*[:|]|\s+(?:in|for|by|from|on|published)\b)|\beditorial\b(?!\s+board)"
                           r"|\bnews\s+story\b|\bstory\s+(?:by|from|in\s+the|on\s+[A-Z])|\b(?:full|entire)\s+story\b", re.I)
_PUBLISHED_IN = re.compile(r"\b(?:(?:first|originally)\s+(?:appeared|published)|(?:appeared|published)\s+(?:in|by)\s+(?:the\s+)?"
                           r"(?!(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|Federal Register|Congressional Record))[A-Z])")
# An opening that says the text is the piece itself: "Doe penned an op-ed in ...", "the following op-ed". A release that
# only mentions an article is the office's own words about it.
_PIECE = r"(?:[\w'\u2019\-]+\s+){0,3}(?:op[- ]?ed|opinion\s+(?:piece|column)|guest\s+column|column)\b"
_IS_THE_PIECE = re.compile(rf"\b(?:penned|wrote|authored|published)\s+(?:an?|the\s+following|this)\s+{_PIECE}|\bthe\s+following\s+{_PIECE}", re.I)
_QUOTED = re.compile(r"[\u201c\"][^\u201d\"]*[\u201d\"]")


def press_article(statement: dict, name: str) -> bool:
    """Is this a news outlet's article copied onto the member's site? It is then not the member's own release.

    Only the text decides, never the address, because offices file their own releases under "in the news" too.
    Any one sign is enough: a headline that says article, op-ed, column, editorial or story; an opening that says the
    text itself is a piece from a paper; a byline, whoever wrote it, since a member's own column in a paper is still a
    reposted piece; a wire or station tag after the place; a text cut short with a last line of dots; "according to a
    news release"; a local dateline with the newspaper form "Doe, R-Hometown" and a weekday where a release says today; or no
    dateline and the member quoted the way reporters do, "Doe said Friday"."""
    text = (statement.get("text") or "").strip()
    head, opening = bill_mentions.headline(statement.get("title")), text[:_OPENING]
    if _SAYS_ARTICLE.search(head) or _IS_THE_PIECE.search(opening) or _PUBLISHED_IN.search(opening):
        return True
    if _STATION.match(text) or _CUT_SHORT.search(text) or _FROM_A_RELEASE.search(text):
        return True
    words = document_families.surname_words(name)
    surname = r"[\s\-]".join(map(re.escape, words))
    lead = text[:350]
    if words and _LOCAL_DATELINE.match(text) and re.search(rf"\b{_DAY}\b", lead) and not re.search(r"\btoday\b", lead, re.I) \
            and re.search(rf"\b{surname}(?:,? Jr\.)?, [RDI]-[A-Z]", text, re.I):
        return True
    if words and not _DATELINE.match(text):
        plain = re.sub(r"\([^)\n]*\)", "", _QUOTED.sub("", text))
        if re.search(rf"\b{surname}\b,?\s+(?:[^.\n]{{0,60}}\s)?(?:said|told\s[^.\n]{{1,40}})\s+{_DAY}\b", plain, re.I):
            return True
    byline = _BYLINE.match(text)
    return bool(byline) and not (byline[1].rstrip().endswith((".", ":", ",", ";")) and len(byline[1]) > 60)


COPY_DAYS, COPY_OF_SHORTER, COPY_OF_BOTH = 7, 0.9, 0.7


def _runs(text: str) -> set[tuple]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {tuple(words[i:i + 5]) for i in range(len(words) - 4)}


def copies(statements: list[dict]) -> set[str]:
    """Ids of releases that repeat another one in the list nearly word for word, within a week of it. Offices file one
    release twice, or a paper's reprint of it. The earlier is kept, then the longer, then the shorter address."""
    kept, out = [], set()
    for one in sorted(statements, key=lambda s: (s["published_at"], -len(s.get("text") or ""), len(s.get("url") or ""), s["id"])):
        day, runs = date.fromisoformat(one["published_at"]), _runs(one.get("text"))
        for other_day, other in kept:
            both = len(runs & other)
            if runs and other and (day - other_day).days <= COPY_DAYS and both >= COPY_OF_SHORTER * min(len(runs), len(other)) \
                    and both >= COPY_OF_BOTH * len(runs | other):
                out.add(one["id"])
                break
        else:
            kept.append((day, runs))
    return out


# --- one release ------------------------------------------------------------------------------------

def release_row(statement: dict, numbers: int) -> dict:
    """What the page may show of one release: date, title, address. Never its text.

    A sentence of the text was tried and dropped: the person-name check holds nearly every sentence that prints a
    bill's name (24 of 1,617 passed), and that check is not to be loosened. A release that names a masked person
    keeps its date and nothing else."""
    row = {"date": statement["published_at"], "id": statement["id"]}
    if privacy.source_is_masked(statement):
        return {**row, "withheld": True}
    row.update(title=bill_mentions.headline(statement.get("title")), url=statement.get("url") or "")
    if statement.get("joint_group"):
        row["joint"] = True
    if numbers > 1:
        row["bills_named"] = numbers
    return row


# --- the match ---------------------------------------------------------------------------------------

def bill_titles(rolls: list[dict]) -> dict[str, str]:
    """{bill: every official title its roll calls printed}, the only thing the matcher knows about a bill."""
    out: dict[str, list[str]] = defaultdict(list)
    for row in rolls:
        for text in (row.get("title"), row.get("vote_title")):
            if text and text not in out[row["bill"]]:
                out[row["bill"]].append(text)
        out[row["bill"]] += []
    return {bill: " | ".join(texts) for bill, texts in out.items()}


_AMENDMENT_TO = re.compile(r"\b(?:Senate|House)(?:[- ]passed)?\s+[Aa]mendments?\s+to\s+(?:the\s+)?$")
_AMENDED_BY = re.compile(r"^[^.\n]{0,60}\bas\s+amended\s+by\s+the\s+(?:Senate|House)\b")


def votes_near(statement: dict, bill: str, rolls: list[dict], chamber: str) -> tuple[list[int], str | None]:
    """(places in `rolls` of the votes this release may stand beside, or why there is none).

    A vote counts when it was taken in the member's own chamber within WINDOW_DAYS of the release and no roll call
    put a new text in place between the two, whichever came first. A vote on the other chamber's amendment is on a new
    text; when no roll call shows the day of that change, the day of the vote itself is used. A release about the other chamber's amendment stands
    only beside a vote on concurring in one: the text may have changed with no roll call at all."""
    day = date.fromisoformat(statement["published_at"])
    own = [at for at, row in enumerate(rolls) if row["chamber"] == chamber]
    if not own:
        return [], "no_vote_in_own_chamber"
    near = [at for at in own if abs((day - date.fromisoformat(rolls[at]["date"])).days) <= WINDOW_DAYS]
    if not near:
        return [], "not_near_a_vote"
    changes, amended = bill_versions.new_text_dates(bill, rolls), bill_versions.amended_dates(rolls)
    said = statement["published_at"]

    def same_text(row: dict) -> bool:
        voted = row["date"]
        if any(voted < changed <= said or said < changed <= voted for changed in [*changes, *amended]):
            return False
        answers = bill_versions._BETWEEN.search(f"{row['question']} {row.get('vote_title') or ''}")
        return not (answers and said < voted and not any(changed <= voted for changed in changes))
    near = [at for at in near if same_text(rolls[at])]
    for value in (statement.get("title") or "", statement.get("text") or ""):
        for found in bill_mentions._BILL.finditer(value) if near else ():
            if bill_mentions._bill_of(found) == bill and (
                    _AMENDMENT_TO.search(value[max(0, found.start() - 60):found.start()]) or _AMENDED_BY.search(value[found.end():found.end() + 120])):
                near = [at for at in near if bill_versions._BETWEEN.search(f"{rolls[at]['question']} {rolls[at].get('vote_title') or ''}")]
    return (near, None) if near else ([], "older_text")


def in_order(rolls: list[dict]) -> list[dict]:
    return sorted(rolls, key=lambda r: (r["date"], r["chamber"], r["session"], r["number"]))


def match(statements, rolls: list[dict], *, roster_table: dict, removed: list | None = None) -> tuple[dict, dict, dict]:
    """({bill: {bioguide: [(statement, how many bill numbers it prints, places of the votes near it)]}}, counts,
    {bill left out: why}). `removed`, when given, collects (why, bill, member, statement id) for the audit.

    In order: the number is this bill's, the release is this member's own, release and votes are about the same law
    (pipeline/bill_versions.py), the release is about the bill, and a vote in the member's chamber was close to it."""
    def drop(why, bill, who, statement):
        stats[why] += 1
        if removed is not None:
            removed.append((why, bill, who, statement["id"]))
    titles, index = bill_titles(rolls), attribution.build_index(roster_table)
    found: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    stats: dict[str, int] = defaultdict(int)
    for statement in statements:
        if statement.get("lane") != 1 or statement.get("syndicated"):
            continue
        named, refused = bill_mentions.named_bills(statement.get("title"), statement.get("text"),
                                                   statement.get("published_at"), titles)
        if not named and not refused:
            continue
        who = own_release(statement, index)
        for bill, why in refused.items():
            drop(f"refused_{why}", bill, who, statement)
        if not named:
            continue
        if not who:
            for bill in named:
                drop("not_on_own_site", bill, None, statement)
            continue
        if press_article(statement, ((roster_table.get("offices") or {}).get(who) or {}).get("name") or ""):
            for bill in named:
                drop("press_article", bill, who, statement)
            continue
        numbers = bill_mentions.count_numbers(statement.get("title"), statement.get("text"))
        for bill in named:
            found[bill][who].append((statement, numbers))
    replaced, other = bill_versions.review(found, rolls)
    left_out = {bill: replaced[bill] for bill in sorted(found, key=bill_mentions.order_key) if bill in replaced}
    by_bill = defaultdict(list)
    for row in rolls:
        by_bill[row["bill"]].append(row)
    table = bill_mentions._names_by_bill()[0]
    kept: dict[str, dict[str, list]] = {}
    for bill, offices in found.items():
        mine = in_order(by_bill[bill])
        names = bill_versions.Bill(bill, mine, table).exact_names()
        for who, items in offices.items():
            again = copies([statement for statement, _n in items]) if len(items) > 1 else ()
            for statement, numbers in items:
                seat = _seat(roster_table, who, statement["published_at"]) or {}
                near: list[int] = []
                if bill in left_out:
                    why = "text_replaced"
                elif statement["id"] in (other.get(bill) or {}).get(who, ()):
                    why = "names_another_act"
                elif not bill_mentions.is_central(statement.get("title"), statement.get("text"), bill, names):
                    why = "not_central"
                elif statement["id"] in again:
                    why = "copy"
                elif bill_mentions.inside_another(statement.get("title"), statement.get("text"), bill, names):
                    why = "inside_another_bill"
                else:
                    near, why = votes_near(statement, bill, mine, seat.get("chamber") or "")
                if why:
                    drop(why, bill, who, statement)
                else:
                    kept.setdefault(bill, {}).setdefault(who, []).append((statement, numbers, tuple(near)))
    stats["matches"] = sum(len(items) for offices in kept.values() for items in offices.values())
    return kept, dict(stats), left_out


# --- the page record ----------------------------------------------------------------------------------

def _vote_id(row: dict) -> str:
    return f"{row['chamber']}-{row['session']}-{row['number']}"


def _seat(roster_table: dict, who: str, day: str) -> dict | None:
    interval = denominators.active_interval((roster_table.get("offices") or {}).get(who) or {}, day)
    if not interval:
        return None
    return {"party": denominators._party(interval.get("party")), "state": interval.get("state"),
            "chamber": (interval.get("chamber") or "").lower(),
            "voting": interval.get("voting_status", "voting") == "voting"}


def _why_absent(roster_table: dict, who: str, row: dict) -> str:
    """Why the official file does not list this member on this roll call, from the date-effective roster."""
    seat = _seat(roster_table, who, row["date"])
    if seat is None:
        intervals = ((roster_table.get("offices") or {}).get(who) or {}).get("intervals") or []
        later = any((i.get("start") or "") > row["date"] for i in intervals)
        earlier = any((i.get("end_exclusive") or "9999") <= row["date"] and (i.get("start") or "") >= "2023" for i in intervals)
        return "not_yet_seated" if later and not earlier else "no_longer_seated" if earlier and not later else "not_seated"
    if seat["chamber"] != row["chamber"]:
        return "other_chamber"
    return "not_listed" if seat["voting"] else "nonvoting"


def _sort_name(name: str, surname: str) -> tuple:
    """The surname as the official files print it. A member on no roll call is sorted by the last word of the name."""
    words = document_families.surname_words(name)
    return (surname or (words[-1] if words else name)).lower(), name


def bill_record(bill: str, rolls: list[dict], releases: dict[str, list], *, roster_table: dict,
                surnames: dict[str, str]) -> dict:
    """Everything one bill page shows. `rolls` are this bill's roll calls, `releases` this bill's matches.

    A member's releases are grouped by the votes near them, so a release is only ever next to those votes. Each group
    also carries every other position the member is recorded with on this bill, in date order, whatever its date, and
    whether that vote was on an earlier or later text than the last vote beside the release."""
    rolls = in_order(rolls)
    sides = bill_versions.text_sides(bill, rolls)
    cast = [{m[0]: m for m in row["members"]} for row in rolls]
    votes = []
    for row in rolls:
        vote = {"id": _vote_id(row), "chamber": row["chamber"], "session": row["session"], "number": row["number"],
                "date": row["date"], "question": row["question"], "result": row["result"], "totals": row["totals"],
                "url": roll_calls.reader_url(row), "sha256": row["sha256"]}
        if row.get("amendment"):
            vote["amendment"] = row["amendment"]
        for field, printed in (("title", row.get("title")), ("described", row.get("vote_title"))):
            if printed and not privacy.is_suppressed(printed):
                vote[field] = printed
        if privacy.is_suppressed(vote["question"]):
            vote["question"] = "Question not shown, for privacy"
        votes.append(vote)
    members = []
    for who, found in releases.items():
        name = ((roster_table.get("offices") or {}).get(who) or {}).get("name") or ""
        if not name:
            continue                                     # never show an id in place of a name
        found = sorted(found, key=lambda item: (item[0]["published_at"], item[0]["id"]))
        seats, groups = [], []
        for near in sorted({item[2] for item in found}):
            positions, absent = [], defaultdict(list)
            for at in near:
                row, mine = rolls[at], cast[at].get(who)
                if mine:
                    positions.append([at, mine[3]])
                    # The House file prints XX as the state of a delegate; the roster names the place.
                    state = (_seat(roster_table, who, row["date"]) or {}).get("state") if mine[2] == "XX" else mine[2]
                    if [mine[1], state] not in [seat[:2] for seat in seats]:
                        seats.append([mine[1], state, row["date"]])
                else:
                    absent[_why_absent(roster_table, who, row)].append(at)
            beside = max([at for at, _position in positions] or near)
            others = [[at, row[who][3], bill_versions.text_relation(sides, at, beside)]
                      for at, row in enumerate(cast) if who in row and at not in near]
            groups.append({"positions": positions, **({"others": others} if others else {}), **({"absent": dict(sorted(absent.items()))} if absent else {}),
                           "releases": [release_row(*item[:2]) for item in found if item[2] == near]})
        if not seats:
            seat = _seat(roster_table, who, found[0][0]["published_at"])
            seats = [[seat["party"], seat["state"], found[0][0]["published_at"]]] if seat else []
        members.append({"bioguide": who, "name": name, "seats": seats, "groups": groups})
    members.sort(key=lambda m: (_sort_name(m["name"], surnames.get(m["bioguide"], "")), m["bioguide"]))
    listed = {m["bioguide"] for m in members}
    everyone = {who for roll in cast for who, m in roll.items() if roll_calls._side(m[3]) in ("yes", "no", "present")}
    return {"schema_version": 1, "object_type": "words_beside_votes", "method": METHOD_NOTE, "bill": bill,
            "rule": RULES, "label": bill_mentions.label(bill), "congress": roll_calls.CONGRESS,
            "window_days": WINDOW_DAYS, "votes": votes, "members": members, "voted_without_release": len(everyone - listed)}


def build(statements, out_dir: Path, *, rolls: list[dict] | None = None, roster_table: dict | None = None) -> dict:
    """Write data/derived/votes/. Returns the counts for the log."""
    started = time.perf_counter()
    folder = Path(out_dir) / FOLDER
    rolls = roll_calls.load_store(roll_calls.SEED, folder / "roll-calls") if rolls is None else rolls
    roster_table = denominators.load_roster() if roster_table is None else roster_table
    found, stats, left_out = match(statements, rolls, roster_table=roster_table)
    by_bill = defaultdict(list)
    for row in rolls:
        by_bill[row["bill"]].append(row)
    surnames = {who: name for row in rolls for who, name in row["surnames"].items()}
    index, changed, kept = [], 0, set()
    for bill in sorted(found, key=bill_mentions.order_key):
        record = bill_record(bill, by_bill[bill], found[bill], roster_table=roster_table, surnames=surnames)
        if not record["members"]:
            continue
        kept.add(f"{bill}.json")
        changed += _write_if_changed(folder / "bills" / f"{bill}.json", record)
        index.append({"bill": bill, "label": record["label"], "title": page_title(record),
                      "house_votes": sum(v["chamber"] == "house" for v in record["votes"]),
                      "senate_votes": sum(v["chamber"] == "senate" for v in record["votes"]),
                      "first_vote": record["votes"][0]["date"], "last_vote": record["votes"][-1]["date"],
                      "members": len(record["members"]),
                      "releases": sum(len(g["releases"]) for m in record["members"] for g in m["groups"])})
    for path in sorted((folder / "bills").glob("*.json")):
        if path.name not in kept:                        # a refused number or a withdrawn match leaves no page
            path.unlink()
            changed += 1
    _write_if_changed(folder / "index.json", {
        "schema_version": 1, "object_type": "words_beside_votes_index", "method": METHOD_NOTE,
        "rule": RULES, "congress": roll_calls.CONGRESS,
        "window_days": WINDOW_DAYS, "roll_calls": len(rolls), "bills_voted_on": len(by_bill),
        "votes_through": {c: max((r["date"] for r in rolls if r["chamber"] == c), default=None) for c in ("house", "senate")},
        "left_out": [{"bill": bill, "label": bill_mentions.label(bill), "why": why} for bill, why in left_out.items()],
        "bills": index})
    stats = {**stats, "bills": len(index), "bills_left_out": len(left_out), "files_changed": changed,
             "elapsed_seconds": round(time.perf_counter() - started, 1)}
    print(f"[words-votes] {stats}")
    return stats


def page_title(record: dict) -> str:
    """The title printed on the latest roll call that printed one."""
    return next((v["title"] for v in reversed(record["votes"]) if v.get("title")), "")


def _write_if_changed(path: Path, value: dict) -> int:
    if util.read_json(path, None) == value:
        return 0
    util.write_json(path, value, indent=None)
    return 1


def member_rows(bioguide: str, folder: Path | None = None) -> list[dict]:
    """One member's rows across every bill, for a member page: the bill, the votes near a release, the releases.
    A bill gives one row for each group of votes, so a release never travels without the votes it was near."""
    out = []
    for path in sorted(((folder or config.DERIVED / FOLDER) / "bills").glob("*.json"),
                       key=lambda p: bill_mentions.order_key(p.stem)):
        record = util.read_json(path, {}) or {}
        for member in record.get("members") or []:
            for group in member["groups"] if member["bioguide"] == bioguide else ():
                out.append({"bill": record["bill"], "label": record["label"], "title": page_title(record),
                            "votes": [{**record["votes"][at], "position": position}
                                      for at, position in group["positions"]],
                            "others": [{**record["votes"][at], "position": position, "text": text}
                                       for at, position, text in group.get("others") or ()],
                            "absent": group.get("absent") or {}, "releases": group["releases"]})
    return out


# --- new roll calls (network) ----------------------------------------------------------------------------

def collect_new(out_dir: Path, *, today: str, budget_seconds: float = 240.0, reread_days: int = 14,
                get=roll_calls.fetch) -> dict:
    """Add roll calls published since the last run, and re-read the last two weeks for official corrections.

    Bounded by time and called with skip-and-log, so it can never hold up the daily run: what is not read today
    is read tomorrow. It writes under data/derived/votes/roll-calls/, never into the committed seed. A new senator
    has no id in the committed table until it is refreshed: those votes are refused, logged, and tried again."""
    if not bill_mentions.FIRST_DAY <= today <= bill_mentions.LAST_DAY:
        return {"skipped": "outside the 119th Congress"}
    folder = Path(out_dir) / FOLDER / "roll-calls"
    held = {(r["chamber"], r["session"], r["number"]): r for r in roll_calls.load_store(roll_calls.SEED, folder)}
    cursor = Path(out_dir) / FOLDER / "roll-calls-cursor.json"
    state = util.read_json(cursor, {}) or {}
    since = (date.fromisoformat(today) - timedelta(days=reread_days)).isoformat()
    session = int(today[:4]) - roll_calls.FIRST_YEAR + 1
    lis = util.read_json(roll_calls.SENATE_IDS, {}) or {}
    stats = {"read": 0, "kept": 0, "refused": 0}
    for chamber in ("house", "senate"):
        name = f"{chamber}-{session}"
        before = state.get(name) or {"last": 0, "refused": []}
        mine = {n: r for (c, s, n), r in held.items() if (c, s) == (chamber, session)}
        last = max([*mine, before["last"]], default=0)
        deadline = time.monotonic() + budget_seconds / 2
        new, seen = roll_calls.collect(chamber, session, lis, start=last + 1, deadline=deadline, get=get)
        # Then, with the time that is left, refused files again and recent votes for official corrections.
        again = sorted({n for n in before["refused"] if n > last - 60} | {n for n, r in mine.items() if r["date"] >= since},
                       reverse=True)
        fixed, reread = roll_calls.collect(chamber, session, lis, numbers=again, deadline=deadline, get=get)
        held.update({(chamber, session, r["number"]): r for r in new + fixed})
        settled = {r["number"] for r in fixed}
        state[name] = {"last": max(last, seen["last"]), "refused": sorted(
            {n for n in before["refused"] if n > last - 60 and n not in settled} | set(seen["refused"]))}
        stats["read"] += seen["read"] + reread["read"]
        stats["kept"] += len(new)
        stats["refused"] += len(seen["refused"])
    # Only months that differ from the committed seed are written, so the seed stays the one copy of the rest.
    seed = roll_calls.pack(roll_calls.load_store(roll_calls.SEED))
    now = roll_calls.pack(list(held.values()))
    moved = {name for name, content in now.items() if content != seed.get(name)}
    stats["files_changed"] = len(roll_calls.write_store(
        [r for r in held.values() if f"{r['chamber']}-{r['date'][:7]}.json" in moved], folder))
    _write_if_changed(cursor, state)
    print(f"[roll-calls] {stats}")
    return stats
