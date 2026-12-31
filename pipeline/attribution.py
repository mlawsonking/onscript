"""Correct a release that upstream filed under a different member with the same surname.

The upstream archive labels each release with a member. For two sites it used the wrong person of
that surname: 977 releases on collins.senate.gov (Susan Collins, R-ME, Senate) carry Mike Collins
(R-GA, House), and 220 on kennedy.house.gov (Tim Kennedy, D-NY, House) carry John Kennedy
(R-LA, Senate), which crosses party. Measured 2026-12-24 over 716,545 raw records.

The raw files are never edited. `normalize` asks this module on every build, so the daily corpus
and the per-Congress archive shards are corrected from the same raw bytes.

A label is replaced only when ALL THREE hold, judged from the committed date-effective roster:
  1. the site has never been listed as the labelled member's own site;
  2. the labelled member was not serving in the site's chamber on the release date;
  3. exactly one member's listed site was this one on that date.
Conditions 1 and 2 are what make this safe. "The site's owner on the date" alone is wrong: Greg
Murphy (R-NC) took over murphy.house.gov from Stephanie Murphy (D-FL) in 2023 and moved his older
releases there, so 275 releases dated inside the other member's term are correctly his. A release
that fails any condition keeps its upstream label.
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from urllib.parse import urlparse

from . import config, denominators

# A path on these shared hosts names an office; the host alone does not.
_SHARED_HOSTS = {"house.gov", "senate.gov"}
_OPEN_END = "9999-12-31"


def _host(url: str | None) -> str:
    try:
        host = (urlparse(url or "").hostname or "").lower()
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") else host


def _site_chamber(host: str) -> str | None:
    if host.endswith(".senate.gov"):
        return "senate"
    return "house" if host.endswith(".house.gov") else None


def _surname(name: str | None) -> str:
    """The last word of a name as a site would spell it: "Everton Blair Jr." gives "blair"."""
    plain = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    words = [w for w in re.findall(r"[a-z]+", plain.replace("'", "")) if w not in {"jr", "sr", "ii", "iii", "iv"}]
    return words[-1] if words else ""


def _unlisted_owner(index: dict, host: str, chamber: str, day: str) -> dict:
    """{bioguide: interval} for a member whose site the term data does not list yet.

    A new member's term can sit in the roster for weeks with no address, so releases that upstream left
    unlabelled went to nobody (tedford.house.gov, from 2026-11-30). The site is that member's when it is named
    for their surname, nobody else was ever listed there, and nobody else of that surname was in that chamber
    on the date."""
    label = host.split(".")[0]
    serving = {bio for bio, spans in index["terms"].items() if _surname(index["names"].get(bio)) == label
               and any(start <= day < end and seat == chamber for start, end, seat in spans)}
    found = {bio: iv for start, end, bio, iv in index.get("unlisted", {}).get((label, chamber), ())
             if start <= day < end}
    listed_before = {owner for _s, _e, owner, _iv in index["sites"].get(host) or []}
    return found if len(found) == 1 and serving == set(found) and listed_before <= set(found) else {}


def build_index(roster_table: dict) -> dict:
    """{"sites": {host: [(start, end, bioguide, interval)]}, "terms": {bioguide: [(start, end, chamber)]}}"""
    sites: dict[str, list] = {}
    terms: dict[str, list] = {}
    names: dict[str, str | None] = {}
    unlisted: dict[tuple[str, str], list] = {}
    for bio, row in (roster_table.get("offices") or {}).items():
        names[bio] = (row.get("name") or "").strip() or None
        for interval in row.get("intervals") or []:
            start, end = interval.get("start") or "", interval.get("end_exclusive") or _OPEN_END
            terms.setdefault(bio, []).append((start, end, (interval.get("chamber") or "").lower()))
            host = _host(interval.get("official_url"))
            if host and host not in _SHARED_HOSTS:
                sites.setdefault(host, []).append((start, end, bio, interval))
            elif not host:
                unlisted.setdefault((_surname(names[bio]), (interval.get("chamber") or "").lower()), []).append(
                    (start, end, bio, interval))
    return {"sites": sites, "terms": terms, "names": names, "unlisted": unlisted}


@lru_cache(maxsize=1)
def _committed_index() -> dict:
    return build_index(denominators.load_roster())


def correct(bioguide: str | None, url: str | None, day: str, *, index: dict | None = None) -> dict | None:
    """The member who published `url`, when upstream's label is provably someone else; else None.

    None means "keep the upstream label". A record with no label at all is given the member whose
    listed site it was on that date, when exactly one was: upstream left 96 releases of five senators
    unlabelled between 2026-06-30 and 2026-12-22, all of one party, and the corpus dropped them."""
    host = _host(url)
    chamber = _site_chamber(host)
    if not chamber:
        return None
    index = index if index is not None else _committed_index()
    listed = index["sites"].get(host) or []
    if bioguide and any(owner == bioguide for _s, _e, owner, _iv in listed):
        return None
    if bioguide and any(start <= day < end and seat == chamber for start, end, seat in index["terms"].get(bioguide, ())):
        return None
    owners = {owner: interval for start, end, owner, interval in listed if start <= day < end}
    if not bioguide and not owners:
        owners = _unlisted_owner(index, host, chamber, day)
    if len(owners) != 1:
        return None
    (owner, interval), = owners.items()
    return {
        "bioguide": owner,
        "name": index["names"].get(owner),
        "party": config.PARTY_NORMALIZE.get((interval.get("party") or "").strip().lower()),
        "state": (interval.get("state") or "").strip() or None,
        "chamber": chamber,
    }
