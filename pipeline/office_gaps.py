"""What the counts leave out: seated offices with no release credited to them, leadership sites, and releases
that reached us with
no text or with a text that is not theirs.

All are computed from the date-effective roster and the records the daily run holds, by one rule for every
party. RUN A writes data/derived/office-gaps.json; the methodology page reads it. An absent release is reported as
"we hold none", never as silence: the source cannot say whether an office posted nothing or was missed."""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from urllib.parse import unquote, urlsplit

from . import attribution, config, denominators, fetch, normalize, util

METHOD_VERSION = "office-gaps-v5"
REDATED_DAYS = 14
SHARED_HEADLINES = 3

# Sites run for a leadership post, not by one member's office. Upstream gives their releases no member. Both
# parties' and both chambers' sites are listed whether or not we hold a release from them.
LEADERSHIP_SITES = {
    "speaker.gov": "Speaker of the House",
    "majorityleader.gov": "House majority leader",
    "majoritywhip.gov": "House majority whip",
    "democraticleader.house.gov": "House Democratic leader",
    "democraticwhip.house.gov": "House Democratic whip",
    "republicanleader.house.gov": "House Republican leader",
    "republicanleader.senate.gov": "Senate Republican leader",
    "republicanwhip.senate.gov": "Senate Republican whip",
    "democraticleader.senate.gov": "Senate Democratic leader",
    "democrats.senate.gov": "Senate Democrats",
    "republican.senate.gov": "Senate Republicans",
}


def address_key(url: str) -> tuple[str, str, str]:
    """One release's address however it was spelled: http or https, www or not, a trailing slash, capitals, the
    order of a query. The source often holds both spellings, one of them with no text."""
    parts = urlsplit((url or "").strip())
    path = re.sub("/+", "/", unquote(parts.path)).rstrip("/").lower()
    query = sorted(q.lower() for q in parts.query.split("&") if q and not q.lower().startswith("utm_"))
    return parts.netloc.lower().removeprefix("www."), path, "&".join(query)


def headline(title: str | None) -> str:
    plain = unicodedata.normalize("NFKD", title or "")
    plain = "".join(c for c in plain if not unicodedata.combining(c)).lower()
    return " ".join(re.findall(r"\w+", re.sub(r"['\u2018\u2019]", "", plain)))


def _same_release(day: str, days, title: str) -> bool:
    """One site, one headline: the same date, or, when the headline is long enough to be particular, within
    REDATED_DAYS. A site that changed its address scheme gave many releases a second date a few days off."""
    if not title:
        return False
    if day in days:
        return True
    if len(title.split()) < 5 or not day:
        return False
    return any(other and abs((date.fromisoformat(day) - date.fromisoformat(other)).days) <= REDATED_DAYS for other in days)


def without_text(records, index: dict) -> tuple[dict, dict]:
    """({party: {"releases", "without_text"}}, {leadership site: the same, with the earliest date among those without}).

    normalize drops a record with no text, so it is in no release total and no phrase count. That is a gap only
    when no other record holds the release, so a bare address is matched first by its spelling, then by site,
    headline and date. The unit is one release."""
    best: dict[tuple, dict] = {}
    for rec in records:
        if (rec.get("url") or "").strip():
            key = address_key(rec["url"])
            if key not in best or not (best[key].get("text") or "").strip():
                best[key] = rec
    known: dict[tuple, set] = {}
    bare = []
    for key, rec in best.items():
        if (rec.get("text") or "").strip():
            known.setdefault((key[0], headline(rec.get("title"))), set()).add((rec.get("date") or "")[:10])
        else:
            bare.append((key, rec))
    missing = set()
    for key, rec in sorted(bare, key=lambda pair: pair[0]):
        title, day = headline(rec.get("title")), (rec.get("date") or "")[:10]
        days = known.setdefault((key[0], title), set())
        if not _same_release(day, days, title):
            missing.add(key)
            days.add(day)                       # a second bare address of the same release is not a second gap
    bare_keys = {key for key, _ in bare}
    parties = {p: {"releases": 0, "without_text": 0} for p in config.ALL_PARTIES}
    sites: dict[str, dict] = {}
    for key, rec in best.items():
        empty, day, url = key in missing, (rec.get("date") or "")[:10], rec["url"].strip()
        if key in bare_keys and not empty:
            continue                            # another record holds this release
        member = rec.get("member") or {}
        owner = attribution.correct(member.get("bioguide_id") or member.get("bioguide"), url, day, index=index)
        party = owner["party"] if owner else normalize._party(member.get("party"))
        host = attribution._host(url)
        if party in parties:
            row = parties[party]
        elif host in LEADERSHIP_SITES:
            row = sites.setdefault(host, {"releases": 0, "without_text": 0, "first": ""})
            if empty and day:
                row["first"] = min(row["first"] or day, day)
        else:
            continue
        row["releases"] += 1
        row["without_text"] += empty
    return parties, sites


def _releases(statements):
    """(party, statement) for each press release that release totals count."""
    for s in statements:
        member = s.get("member") or {}
        if s.get("lane") == 1 and member.get("bioguide") and member.get("party") in config.ALL_PARTIES:
            yield member["party"], s


def shared_text_ids(statements) -> set:
    """Ids of releases whose text the same office has under SHARED_HEADLINES or more different headlines. Such a
    text is a website box, an office address or another item. It can be the true text of at most one of them, and
    that one is included too. A box seen under fewer headlines, or one that differs by a word, is not found.
    phrase_evidence and build_concordance show none of these as a receipt: the text is not known to be theirs."""
    groups: dict[tuple, list] = {}
    for _party, s in _releases(statements):
        body = " ".join((s.get("text") or "").split()).lower()
        groups.setdefault((s["member"]["bioguide"], util.sha256_hex(body)), []).append(s)
    return {s.get("id") for rows in groups.values()
            if len({headline(s.get("title")) for s in rows}) >= SHARED_HEADLINES for s in rows}


def link_key(url: str | None) -> str:
    """A release's address as the public file carries it: hashed, because an address can hold a person's name."""
    return util.sha256_hex((url or "").strip())[:16]


def shared_text_links(statements) -> list[str]:
    """link_key of every release in shared_text_ids. The page reads it, so a receipt built before the rule
    existed is not shown either."""
    shared = shared_text_ids(statements)
    return sorted({link_key(s.get("url")) for _party, s in _releases(statements) if s.get("id") in shared})


def shared_text(statements) -> dict:
    """{party: {"releases", "same_text"}} from shared_text_ids."""
    shared = shared_text_ids(statements)
    parties = {p: {"releases": 0, "same_text": 0} for p in config.ALL_PARTIES}
    for party, s in _releases(statements):
        parties[party]["releases"] += 1
        parties[party]["same_text"] += s.get("id") in shared
    return parties


def second_copies(statements) -> dict:
    """{party: N}: releases beyond the first with one site, one date and one headline. Each is in the release
    totals again. A copy whose headline or date was changed is not found, so this is a minimum."""
    seen: set[tuple] = set()
    extra = {p: 0 for p in config.ALL_PARTIES}
    for party, s in _releases(statements):
        key = (address_key(s.get("url") or "")[0], s.get("published_at"), headline(s.get("title")))
        if not key[2]:
            continue
        extra[party] += key in seen
        seen.add(key)
    return extra


def build(statements, records=(), roster_table: dict | None = None) -> dict:
    """The record the methodology page prints. The window is the public one, cut at the roster's horizon."""
    table = denominators.load_roster() if roster_table is None else roster_table
    index = attribution.build_index(table)
    statements = list(statements)
    credited: set[str] = set()
    sites: dict[str, dict] = {}
    last = ""
    for s in statements:
        if s.get("lane") != 1:
            continue
        day = s.get("published_at") or ""
        last = max(last, day)
        # A stored release with no member is read by the same site rule that normalize applies.
        bio = (s.get("member") or {}).get("bioguide") or (attribution.correct(
            None, s.get("url"), day, index=index) or {}).get("bioguide")
        if bio:
            # One release on any date in the archive is enough: the page claims only that we hold none.
            credited.add(bio)
            continue
        host = attribution._host(s.get("url"))
        if host in LEADERSHIP_SITES:
            row = sites.setdefault(host, {"site": host, "label": LEADERSHIP_SITES[host], "releases": 0, "first": day})
            row["releases"] += 1
            row["first"] = min(row["first"], day)
    horizon = denominators.roster_horizon(table)
    through = min(last, horizon) if last and horizon else ""
    parties = {p: {"offices": 0, "none_held": []} for p in config.ALL_PARTIES}
    text_gaps, site_gaps = without_text(records, index)
    for host, gap in site_gaps.items():
        row = sites.setdefault(host, {"site": host, "label": LEADERSHIP_SITES[host], "releases": 0, "first": ""})
        row.update({"without_text": gap["without_text"], "first_address": gap["first"]})
    for bio, row in sorted((table.get("offices") or {}).items()):
        # Seated for at least one day of the window. A member who changed party counts once, under the latest.
        seated = [iv for iv in row.get("intervals") or []
                  if (iv.get("start") or "") <= through and (iv.get("end_exclusive") or "9999") > config.STAGE1_EPOCH]
        party = denominators._party(max(seated, key=lambda iv: iv["start"]).get("party")) if seated else None
        if party not in parties:
            continue
        parties[party]["offices"] += 1
        if bio not in credited:
            parties[party]["none_held"].append({"bioguide": bio, "name": row.get("name") or ""})
    return {"schema_version": 1, "method_version": METHOD_VERSION, "since": config.STAGE1_EPOCH, "through": through,
            "parties": parties, "text_gaps": text_gaps, "shared_text": shared_text(statements),
            "second_copies": second_copies(statements), "shared_text_links": shared_text_links(statements),
            "leadership_sites": sorted(sites.values(), key=lambda r: r["site"])}


def refresh() -> bool:
    """Write office-gaps.json when it is missing or was made by another method, from the restored state. RUN A
    writes it on every run; this covers a page built between a change of method and the next RUN A."""
    path, held = config.DERIVED / "office-gaps.json", config.STATE / "statements.jsonl.gz"
    try:
        if (util.read_json(path, None) or {}).get("method_version") == METHOD_VERSION or not held.is_file():
            return False
        records = fetch.load_mirror()
        if not records:
            return False
        util.write_json(path, build(util.iter_jsonl(held), records))
        return True
    except Exception as error:  # the page then says it without figures
        print(f"[office-gaps] not refreshed (skip-and-log): {error}")
        return False
