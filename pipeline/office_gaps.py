"""What the counts leave out: seated offices with no release credited to them, leadership sites, and releases
that reached us as an address with no text.

All are computed from the date-effective roster and the records the daily run holds, by one rule for every
party. RUN A writes data/derived/office-gaps.json; the methodology page reads it. An absent release is reported as
"we hold none", never as silence: the source cannot say whether an office posted nothing or was missed."""
from __future__ import annotations

from . import attribution, config, denominators, normalize

METHOD_VERSION = "office-gaps-v2"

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


def without_text(records, index: dict) -> tuple[dict, dict]:
    """({party: {"addresses", "without_text"}}, {leadership site: the same, with the earliest date among those without}).

    normalize drops a record with no text, so it is in no release total and no phrase count. The unit is one
    address: an address that came back twice counts as held when either record has text."""
    best: dict[str, dict] = {}
    for rec in records:
        url = (rec.get("url") or "").strip()
        if url and (url not in best or not (best[url].get("text") or "").strip()):
            best[url] = rec
    parties = {p: {"addresses": 0, "without_text": 0} for p in config.ALL_PARTIES}
    sites: dict[str, dict] = {}
    for url, rec in best.items():
        empty, day = not (rec.get("text") or "").strip(), (rec.get("date") or "")[:10]
        member = rec.get("member") or {}
        owner = attribution.correct(member.get("bioguide_id") or member.get("bioguide"), url, day, index=index)
        party = owner["party"] if owner else normalize._party(member.get("party"))
        host = attribution._host(url)
        if party in parties:
            row = parties[party]
        elif host in LEADERSHIP_SITES:
            row = sites.setdefault(host, {"addresses": 0, "without_text": 0, "first": ""})
            if empty and day:
                row["first"] = min(row["first"] or day, day)
        else:
            continue
        row["addresses"] += 1
        row["without_text"] += empty
    return parties, sites


def build(statements, records=(), roster_table: dict | None = None) -> dict:
    """The record the methodology page prints. The window is the public one, cut at the roster's horizon."""
    table = denominators.load_roster() if roster_table is None else roster_table
    index = attribution.build_index(table)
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
            "parties": parties, "text_gaps": text_gaps, "leadership_sites": sorted(sites.values(), key=lambda r: r["site"])}
