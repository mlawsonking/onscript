"""Official roll calls of one Congress: fetch, check, and keep in a compact committed form.

Sources, both public and official: the House Clerk's roll-call XML and the Senate's roll-call XML. A roll call
is kept only when its subject is a bill or a joint resolution. Procedural and amendment votes are kept, under
the question the official record prints. Each member's position is kept exactly as printed.

A roll call whose member positions do not add up to its own official totals is refused, never repaired.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from itertools import count
from pathlib import Path

from . import config, util

CONGRESS = 119
FIRST_YEAR = 2025                      # session 1 of the 119th; session 2 is the next year
SCHEMA_VERSION = 1
SENATE_IDS = config.REFERENCE / "roll-calls" / "senate-ids.json"
SEED = config.REFERENCE / "roll-calls" / str(CONGRESS)       # committed once, never rewritten by a daily run
USER_AGENT = "Mozilla/5.0 (compatible; public roll-call reader)"
PAUSE_SECONDS = {"clerk.house.gov": 1.0, "www.senate.gov": 2.5}   # the Senate refuses faster readers for a while

# Bills and joint resolutions only. A simple or concurrent resolution (a rule, a budget resolution) is a
# different measure with its own number, and a vote on one is never shown as a vote on the bill it mentions.
BILL_TYPES = {"HR": "hr", "S": "s", "HJRES": "hjres", "SJRES": "sjres"}
YES, NO = {"Yea", "Aye"}, {"Nay", "No"}
PARTY_WORD = {"Republican": "R", "Democratic": "D", "Independent": "I"}


class Refused(ValueError):
    """The official file does not agree with itself, or cannot be read with certainty."""


class Busy(RuntimeError):
    """The server asked us to stop. Reading ends there and resumes on a later run."""


def house_url(year: int, number: int) -> str:
    return f"https://clerk.house.gov/evs/{year}/roll{number:03d}.xml"


def senate_url(congress: int, session: int, number: int) -> str:
    return (f"https://www.senate.gov/legislative/LIS/roll_call_votes/vote{congress}{session}/"
            f"vote_{congress}_{session}_{number:05d}.xml")


def reader_url(row: dict) -> str:
    """The official page a reader can open. The Senate serves the same vote as a web page; the House XML is one."""
    return row["url"][:-4] + ".htm" if row["chamber"] == "senate" else row["url"]


def _ws(value) -> str:
    return " ".join(str(value or "").split())


def _int(value) -> int:
    return int(_ws(value) or 0)


def bill_id(kind: str, number: str) -> str | None:
    """'H J RES', '20' -> 'hjres20'. None for anything that is not a bill or joint resolution."""
    kind = BILL_TYPES.get(re.sub(r"[\s.]", "", kind or "").upper())
    number = _ws(number)
    return f"{kind}{int(number)}" if kind and number.isdigit() else None


def parse_house(raw: bytes) -> dict:
    root = ET.fromstring(raw)
    meta = root.find("vote-metadata")
    legis = re.fullmatch(r"(.*?)\s*(\d+)", _ws(meta.findtext("legis-num")))
    totals = meta.find("vote-totals/totals-by-vote")
    row = {
        "chamber": "house", "congress": _int(meta.findtext("congress")),
        "session": int(_ws(meta.findtext("session"))[0]), "number": _int(meta.findtext("rollcall-num")),
        "date": datetime.strptime(_ws(meta.findtext("action-date")), "%d-%b-%Y").date().isoformat(),
        "bill": bill_id(*legis.groups()) if legis else None,
        "question": _ws(meta.findtext("vote-question")),
        "title": _ws(meta.findtext("vote-desc")),
        "amendment": _ws(meta.findtext("amendment-num")),
        "result": _ws(meta.findtext("vote-result")),
        "totals": None, "members": [], "surnames": {},
    }
    if totals is None:                          # the election of a Speaker is by name, not yea or nay
        return row
    row["totals"] = {"yes": _int(totals.findtext("yea-total")), "no": _int(totals.findtext("nay-total")),
                     "present": _int(totals.findtext("present-total")),
                     "not_voting": _int(totals.findtext("not-voting-total"))}
    row["party_totals"] = {
        PARTY_WORD[_ws(p.findtext("party"))]: [_int(p.findtext(f"{k}-total")) for k in ("yea", "nay", "present", "not-voting")]
        for p in meta.iterfind("vote-totals/totals-by-party") if _ws(p.findtext("party")) in PARTY_WORD}
    for vote in root.iter("recorded-vote"):
        who = vote.find("legislator")
        row["members"].append([who.get("name-id"), who.get("party"), who.get("state"), _ws(vote.findtext("vote"))])
        row["surnames"][who.get("name-id")] = _ws(who.get("sort-field"))
    return row


def parse_senate(raw: bytes, lis: dict[str, str]) -> dict:
    root = ET.fromstring(raw)
    document, amendment = root.find("document"), root.find("amendment")
    get = lambda node, tag: _ws(node.findtext(tag)) if node is not None else ""  # noqa: E731
    bill = bill_id(get(document, "document_type"), get(document, "document_number"))
    title = get(document, "document_title") if bill else ""
    if not bill:                                # some amendment votes name the bill only as the thing amended
        target = re.fullmatch(r"([A-Za-z. ]+?)\s*(\d+)", get(amendment, "amendment_to_document_number"))
        bill = bill_id(*target.groups()) if target else None
        title = get(amendment, "amendment_to_document_short_title") if bill else ""
    row = {
        "chamber": "senate", "congress": _int(root.findtext("congress")), "session": _int(root.findtext("session")),
        "number": _int(root.findtext("vote_number")),
        "date": datetime.strptime(re.sub(r",\s+\d+:.*$", "", _ws(root.findtext("vote_date"))), "%B %d, %Y").date().isoformat(),
        "bill": bill, "question": _ws(root.findtext("vote_question_text")), "title": title,
        "vote_title": _ws(root.findtext("vote_title")), "amendment": get(amendment, "amendment_number"),
        "result": _ws(root.findtext("vote_result")),
        "totals": {"yes": _int(root.findtext("count/yeas")), "no": _int(root.findtext("count/nays")),
                   "present": _int(root.findtext("count/present")), "not_voting": _int(root.findtext("count/absent"))},
        "members": [], "surnames": {},
    }
    for member in root.iter("member"):
        who = lis.get(_ws(member.findtext("lis_member_id")))
        if not who:
            raise Refused(f"no bioguide id for Senate id {_ws(member.findtext('lis_member_id'))}")
        row["members"].append([who, _ws(member.findtext("party")), _ws(member.findtext("state")),
                               _ws(member.findtext("vote_cast"))])
        row["surnames"][who] = _ws(member.findtext("last_name"))
    return row


def _side(position: str) -> str:
    if position in YES:
        return "yes"
    if position in NO:
        return "no"
    if position == "Not Voting":
        return "not_voting"
    if position.startswith("Present"):          # the Senate also prints "Present, Giving Live Pair"
        return "present"
    raise Refused(f"unknown position {position!r}")


def verify(row: dict) -> dict:
    """The row, once every position adds up to the official totals, overall and by party. Raises Refused."""
    if row.get("totals") is None or not row["members"]:
        raise Refused("no yea and nay totals")
    ids = [m[0] for m in row["members"]]
    if len(ids) != len(set(ids)) or not all(re.fullmatch(r"[A-Z]\d{6}", i or "") for i in ids):
        raise Refused("a member is listed twice or without an id")
    tally = Counter(_side(m[3]) for m in row["members"])
    if {k: tally[k] for k in row["totals"]} != row["totals"]:
        raise Refused(f"positions {dict(tally)} do not match the official totals {row['totals']}")
    by_party: dict[str, Counter] = {}
    for _who, party, _state, position in row["members"]:
        by_party.setdefault(party, Counter())[_side(position)] += 1
    for party, official in (row.get("party_totals") or {}).items():
        mine = by_party.get(party, Counter())
        if [mine[k] for k in ("yes", "no", "present", "not_voting")] != official:
            raise Refused(f"party {party} positions do not match the official party totals")
    return row


# --- fetch ---------------------------------------------------------------------------------------

def fetch(url: str, *, cache: Path | None = None, refresh: bool = False) -> bytes | None:
    """One polite request. None when the server has no such roll call (the House answers 404 or 500)."""
    path = cache / url.rsplit("/", 1)[1].replace("roll", f"house_{url.split('/')[-2]}_") if cache else None
    if path and path.exists() and not refresh:
        return path.read_bytes()
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        if error.code in (404, 500):
            return None
        if error.code in (403, 429, 503):
            raise Busy(f"{url} answered {error.code}") from error
        raise
    finally:
        time.sleep(PAUSE_SECONDS.get(url.split("/")[2], 1.0))
    if b"<rollcall-vote" not in raw[:3000] and b"<roll_call_vote" not in raw[:3000]:
        return None                             # the Senate answers a missing vote with an ordinary web page
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return raw


def read_one(raw: bytes, chamber: str, session: int, number: int, url: str, lis: dict[str, str]) -> dict | None:
    """The checked row, or None when the vote is not on a bill or joint resolution. Raises Refused."""
    try:
        row = parse_house(raw) if chamber == "house" else parse_senate(raw, lis)
    except (ET.ParseError, ValueError, AttributeError, KeyError, TypeError) as error:
        raise error if isinstance(error, Refused) else Refused(f"unreadable file: {error}") from error
    if (row["congress"], row["session"], row["number"]) != (CONGRESS, session, number):
        raise Refused("the file is for a different roll call than its address")
    return {**verify(row), "url": url, "sha256": hashlib.sha256(raw).hexdigest()} if row["bill"] else None


def url_of(chamber: str, session: int, number: int) -> str:
    return (house_url(FIRST_YEAR + session - 1, number) if chamber == "house"
            else senate_url(CONGRESS, session, number))


def collect(chamber: str, session: int, lis: dict[str, str], *, start: int = 1, numbers: list[int] | None = None,
            deadline: float | None = None, get=fetch, log=print) -> tuple[list[dict], dict]:
    """The roll calls in `numbers`, or every one from `start` to the last published. Returns (kept rows, counts).

    One bad file is refused, logged and listed; it never stops the rest. Reading ends at three missing numbers in
    a row, at the deadline, or when the server says it is busy."""
    kept, stats, missing = [], {"read": 0, "last": start - 1, "not_a_bill": 0, "refused": [], "complete": False}, 0
    for number in numbers if numbers is not None else count(start):
        if missing == 3:
            break
        if deadline is not None and time.monotonic() >= deadline:
            return kept, stats
        url = url_of(chamber, session, number)
        try:
            raw = get(url)
        except Busy as error:
            log(f"[roll-calls] stopped: {error}")
            return kept, stats
        if raw is None:
            missing += 1
        else:
            missing = 0
            stats["read"] += 1
            stats["last"] = number
            try:
                row = read_one(raw, chamber, session, number, url, lis)
                if row:
                    kept.append(row)
                else:
                    stats["not_a_bill"] += 1
            except Refused as error:
                stats["refused"].append(number)
                log(f"[roll-calls] refused {url}: {error}")
    stats["complete"] = True
    return kept, stats


def lis_ids(legislators: list[dict]) -> dict[str, str]:
    """{Senate LIS id: bioguide id} from unitedstates/congress-legislators (CC0)."""
    return {row["id"]["lis"]: row["id"]["bioguide"] for row in legislators
            if (row.get("id") or {}).get("lis") and row["id"].get("bioguide")}


# --- compact store ---------------------------------------------------------------------------------
# One file per chamber and month. A roll call stores one character per member of that file's member list, so a
# House vote is about 450 characters. `positions` says what each character stands for, as officially printed.
_CODES = {"Yea": "Y", "Aye": "A", "Nay": "N", "No": "O", "Present": "P", "Not Voting": "-"}
ABSENT = "."                                    # not on that roll call at all
_KEEP = ("session", "number", "date", "bill", "question", "title", "vote_title", "amendment", "result", "totals",
         "url", "sha256")


def pack(rows: list[dict]) -> dict[str, dict]:
    """{file name: content}. Pure and ordered, so an unchanged month is an unchanged file."""
    months: dict[str, list[dict]] = {}
    for row in rows:
        months.setdefault(f"{row['chamber']}-{row['date'][:7]}.json", []).append(row)
    out = {}
    for name, group in sorted(months.items()):
        members = sorted({tuple(m[:3]) for row in group for m in row["members"]})
        printed = sorted({m[3] for row in group for m in row["members"]})
        codes, spare = {}, iter("abcdefgh")
        for text in printed:
            codes[text] = _CODES.get(text) or next(spare)
        rolls = []
        for row in sorted(group, key=lambda r: (r["session"], r["number"])):
            cast = {tuple(m[:3]): codes[m[3]] for m in row["members"]}
            rolls.append({**{k: row[k] for k in _KEEP if row.get(k)},
                          "cast": "".join(cast.get(m, ABSENT) for m in members)})
        out[name] = {"schema_version": SCHEMA_VERSION, "congress": CONGRESS, "chamber": group[0]["chamber"],
                     "positions": {code: text for text, code in sorted(codes.items())},
                     "surnames": dict(sorted({who: name for row in group for who, name in row["surnames"].items()}.items())),
                     "members": [list(m) for m in members], "rolls": rolls}
    return out


def unpack(content: dict) -> list[dict]:
    rows = []
    for roll in content.get("rolls") or []:
        members = [[*who, content["positions"][code]]
                   for who, code in zip(content["members"], roll["cast"], strict=True) if code != ABSENT]
        row = {k: v for k, v in roll.items() if k != "cast"}
        rows.append({"title": "", **row, "chamber": content["chamber"], "congress": content["congress"],
                     "members": members, "surnames": {m[0]: content["surnames"].get(m[0], "") for m in members}})
    return rows


def write_store(rows: list[dict], folder: Path) -> list[str]:
    """Write only the months whose content changed. Returns their names."""
    changed = []
    for name, content in pack(rows).items():
        lists = {k: v for k, v in content.items() if k not in ("rolls", "members")}
        text = (json.dumps(lists, ensure_ascii=False, sort_keys=True)[:-1]
                + ', "members": ' + json.dumps(content["members"], ensure_ascii=False, separators=(",", ":"))
                + ',\n"rolls": [\n'
                + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in content["rolls"])
                + "\n]}\n")
        path = folder / name
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            changed.append(name)
    return changed


def load_store(*folders: Path) -> list[dict]:
    """Every kept roll call, a later folder winning. Each row is checked against its totals again on the way in."""
    rows: dict[tuple, dict] = {}
    for folder in folders:
        for path in sorted(Path(folder).glob("*.json")) if Path(folder).exists() else []:
            for row in unpack(util.read_json(path, {}) or {}):
                try:
                    rows[(row["chamber"], row["session"], row["number"])] = verify(row)
                except Refused as error:
                    print(f"[roll-calls] refused stored {row['chamber']} {row['session']}-{row['number']}: {error}")
    return [rows[key] for key in sorted(rows)]
