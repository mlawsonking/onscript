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
from urllib.parse import urlsplit

from . import attribution, bill_mentions, config, denominators, document_families, privacy, roll_calls, util

METHOD_NOTE = "words-beside-votes-v1"
FOLDER = "votes"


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


_PRESS_PATH = re.compile(r"/(?:in-the-news|news-clips?|press-clips?|news-articles?|news-coverage)(?:/|$)", re.I)
_BYLINE = re.compile(r"\s*By[ \t]+([A-Z][^\n]{1,110})(?:\n|$)")


def press_article(statement: dict, name: str) -> bool:
    """Is this a news outlet's article copied onto the member's site? It is then not the member's own release.

    Two plain signs: the site files it under a press-clippings address, or the text opens with a byline that does
    not carry the member's surname. A member's own opinion piece ("By Rep. Jane Doe") stays."""
    if _PRESS_PATH.search(urlsplit(statement.get("url") or "").path):
        return True
    byline = _BYLINE.match(statement.get("text") or "")
    if not byline or byline[1].rstrip().endswith((".", ":", ",", ";")) and len(byline[1]) > 60:
        return False
    wanted = " ".join(document_families.surname_words(name))
    return not wanted or f" {wanted} " not in f" {' '.join(document_families._name_words(byline[1]))} "


# --- one release ------------------------------------------------------------------------------------

def release_row(statement: dict, numbers: int) -> dict:
    """What the page may show of one release: date, title, address. Never its text.

    A sentence of the text was tried and dropped: the person-name check holds nearly every sentence that prints a
    bill's name (24 of 1,617 passed), and that check is not to be loosened. A release that names a masked person
    keeps its date and nothing else."""
    row = {"date": statement["published_at"], "id": statement["id"]}
    if privacy.source_is_masked(statement):
        return {**row, "withheld": True}
    row.update(title=" ".join(re.split(r"\n\s*\n", (statement.get("title") or "").strip())[0].split()), url=statement.get("url") or "")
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


def match(statements, rolls: list[dict], *, roster_table: dict) -> tuple[dict, dict]:
    """({bill: {bioguide: [(statement, how many bill numbers the release prints)]}}, counts)."""
    titles, index = bill_titles(rolls), attribution.build_index(roster_table)
    found: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    stats: dict[str, int] = defaultdict(int)
    for statement in statements:
        if statement.get("lane") != 1 or statement.get("syndicated"):
            continue
        named, refused = bill_mentions.named_bills(statement.get("title"), statement.get("text"),
                                                   statement.get("published_at"), titles)
        for why in refused.values():
            stats[f"refused_{why}"] += 1
        if not named:
            continue
        who = own_release(statement, index)
        if not who:
            stats["not_on_own_site"] += len(named)
            continue
        if press_article(statement, ((roster_table.get("offices") or {}).get(who) or {}).get("name") or ""):
            stats["press_article"] += len(named)
            continue
        numbers = bill_mentions.count_numbers(statement.get("title"), statement.get("text"))
        for bill in named:
            found[bill][who].append((statement, numbers))
            stats["matches"] += 1
    return found, dict(stats)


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
    """Everything one bill page shows. `rolls` are this bill's roll calls, `releases` this bill's matches."""
    rolls = sorted(rolls, key=lambda r: (r["date"], r["chamber"], r["session"], r["number"]))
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
        positions, absent, seats = [], defaultdict(list), []
        for at, row in enumerate(rolls):
            mine = cast[at].get(who)
            if mine:
                positions.append([at, mine[3]])
                # The House file prints XX as the state of a delegate; the roster names the place.
                state = (_seat(roster_table, who, row["date"]) or {}).get("state") if mine[2] == "XX" else mine[2]
                if not seats or seats[-1][:2] != [mine[1], state]:
                    seats.append([mine[1], state, row["date"]])
            else:
                absent[_why_absent(roster_table, who, row)].append(at)
        found = sorted(found, key=lambda item: (item[0]["published_at"], item[0]["id"]))
        if not seats:
            seat = _seat(roster_table, who, found[0][0]["published_at"])
            seats = [[seat["party"], seat["state"], found[0][0]["published_at"]]] if seat else []
        members.append({"bioguide": who, "name": name, "seats": seats, "positions": positions,
                        **({"absent": dict(sorted(absent.items()))} if absent else {}),
                        "releases": [release_row(*item) for item in found]})
    members.sort(key=lambda m: (_sort_name(m["name"], surnames.get(m["bioguide"], "")), m["bioguide"]))
    listed = {m["bioguide"] for m in members}
    everyone = {who for roll in cast for who, m in roll.items() if roll_calls._side(m[3]) in ("yes", "no", "present")}
    return {"schema_version": 1, "object_type": "words_beside_votes", "method": METHOD_NOTE, "bill": bill,
            "rule": bill_mentions.RULE_VERSION, "label": bill_mentions.label(bill), "congress": roll_calls.CONGRESS,
            "votes": votes, "members": members, "voted_without_release": len(everyone - listed)}


def build(statements, out_dir: Path, *, rolls: list[dict] | None = None, roster_table: dict | None = None) -> dict:
    """Write data/derived/votes/. Returns the counts for the log."""
    started = time.perf_counter()
    folder = Path(out_dir) / FOLDER
    rolls = roll_calls.load_store(roll_calls.SEED, folder / "roll-calls") if rolls is None else rolls
    roster_table = denominators.load_roster() if roster_table is None else roster_table
    found, stats = match(statements, rolls, roster_table=roster_table)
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
                      "releases": sum(len(m["releases"]) for m in record["members"])})
    for path in sorted((folder / "bills").glob("*.json")):
        if path.name not in kept:                        # a refused number or a withdrawn match leaves no page
            path.unlink()
            changed += 1
    _write_if_changed(folder / "index.json", {
        "schema_version": 1, "object_type": "words_beside_votes_index", "method": METHOD_NOTE,
        "rule": bill_mentions.RULE_VERSION, "congress": roll_calls.CONGRESS,
        "roll_calls": len(rolls), "bills_voted_on": len(by_bill),
        "votes_through": {c: max((r["date"] for r in rolls if r["chamber"] == c), default=None) for c in ("house", "senate")},
        "bills": index})
    stats = {**stats, "bills": len(index), "files_changed": changed,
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
    """One member's rows across every bill, for a member page: the bill, the votes, the positions, the releases."""
    out = []
    for path in sorted(((folder or config.DERIVED / FOLDER) / "bills").glob("*.json"),
                       key=lambda p: bill_mentions.order_key(p.stem)):
        record = util.read_json(path, {}) or {}
        for member in record.get("members") or []:
            if member["bioguide"] == bioguide:
                out.append({"bill": record["bill"], "label": record["label"], "title": page_title(record),
                            "votes": [{**record["votes"][at], "position": position}
                                      for at, position in member["positions"]],
                            "absent": member.get("absent") or {}, "releases": member["releases"]})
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
