"""What the counts leave out: seated offices with no release credited to them, and leadership sites.

Both are computed from the date-effective roster and the statements the daily run holds, by one rule for every
party. RUN A writes data/derived/office-gaps.json; the methodology page reads it. An absent release is reported as
"we hold none", never as silence: the source cannot say whether an office posted nothing or was missed."""
from __future__ import annotations

from . import attribution, config, denominators

METHOD_VERSION = "office-gaps-v1"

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


def build(statements, roster_table: dict | None = None) -> dict:
    """The record the methodology page prints. The window is the public one, cut at the roster's horizon."""
    table = denominators.load_roster() if roster_table is None else roster_table
    credited: set[str] = set()
    sites: dict[str, dict] = {}
    last = ""
    for s in statements:
        if s.get("lane") != 1:
            continue
        day = s.get("published_at") or ""
        last = max(last, day)
        bio = (s.get("member") or {}).get("bioguide")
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
            "parties": parties, "leadership_sites": sorted(sites.values(), key=lambda r: r["site"])}
