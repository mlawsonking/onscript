"""Render data/derived/members/*.json: one page per member and one list of members.

Rendered only when FEATURES["member_pages"] is on, from the committed JSON alone. Every member gets the
same sections in the same order; a section with nothing in it says so. The styles and the script are two small
files beside the pages, so 557 pages do not each carry a copy and no other page changes when the flag does.

The caller passes `safe_url` and `page` because pipeline/site.py also runs as a script, and importing it
from here would load a second copy of the site.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

from . import config, privacy
from .member_pages import DIRNAME, REPOST_DAYS

PARTY = {"D": "Democrat", "R": "Republican", "I": "Independent"}
CHAMBER = {"house": "House", "senate": "Senate"}
SHOWN_FIRST = 12          # phrases before the rest fold away, for everyone; the fold holds all of them, script or not
AXIS_TOPS = (10, 20, 50, 100, 200, 500, 1000, 2000, 5000)
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
STATES = {
    "AK": "Alaska", "AL": "Alabama", "AR": "Arkansas", "AS": "American Samoa", "AZ": "Arizona",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DC": "District of Columbia",
    "DE": "Delaware", "FL": "Florida", "GA": "Georgia", "GU": "Guam", "HI": "Hawaii", "IA": "Iowa",
    "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "MA": "Massachusetts", "MD": "Maryland", "ME": "Maine", "MI": "Michigan", "MN": "Minnesota",
    "MO": "Missouri", "MP": "Northern Mariana Islands", "MS": "Mississippi", "MT": "Montana",
    "NC": "North Carolina", "ND": "North Dakota", "NE": "Nebraska", "NH": "New Hampshire",
    "NJ": "New Jersey", "NM": "New Mexico", "NV": "Nevada", "NY": "New York", "OH": "Ohio",
    "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "PR": "Puerto Rico", "RI": "Rhode Island",
    "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah",
    "VA": "Virginia", "VI": "U.S. Virgin Islands", "VT": "Vermont", "WA": "Washington",
    "WI": "Wisconsin", "WV": "West Virginia", "WY": "Wyoming",
}

STYLE = """.mhead{display:flex; flex-wrap:wrap; align-items:center; gap:6px 12px; margin:4px 0 0; font-size:15.5px; color:var(--muted)}
ul.mrows{list-style:none; margin:14px 0; padding:0; display:grid; gap:0 28px;
  grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr))}
ul.mrows li{padding:10px 0; border-bottom:1px solid var(--line); min-width:0}
ul.mrows .mp{font-weight:600; overflow-wrap:anywhere}
ul.mrows .mm{font-size:13.5px; color:var(--muted); margin-top:2px}
ul.mrows .ml{display:flex; flex-wrap:wrap; gap:0 6px; font-size:14px; font-variant-numeric:tabular-nums}
ul.mrows a,.mhead a,.mback a,.mfix a{display:inline-flex; align-items:center; min-height:44px}
ul.mrows .ml>*{display:inline-flex; align-items:center; min-height:44px; padding-right:10px}
ul.mrows .mp a{padding-right:12px}
details.method>summary{min-height:44px; display:flex; align-items:center}
.mlist-tools{display:flex; flex-wrap:wrap; gap:10px 16px; margin:16px 0 4px}
.mlist-tools[hidden]{display:none}
.mlist-tools label{font-size:13px; color:var(--muted); display:flex; flex-direction:column; gap:3px}
.mlist-tools select,.mlist-tools input{min-height:44px; font:inherit; font-size:16px; padding:7px 9px; border:1px solid var(--line);
  border-radius:6px; background:var(--panel); color:var(--ink)}
.mseats{margin-top:16px}
.mseats .md{white-space:nowrap; font-variant-numeric:tabular-nums}
@media (max-width:480px){.mseats th,.mseats td{padding-left:0; padding-right:10px; font-size:13.5px}}
.mchart text{font-family:inherit; font-size:11px; font-variant-numeric:tabular-nums; text-anchor:middle; fill:var(--axistext)}
.mchart .n{fill:var(--ink)}
.mchart .y{font-weight:600; text-anchor:start; fill:var(--muted)}
.mchart .a{text-anchor:end}
/* A right-to-left box opens at its right edge, so the newest months show first with no script. */
.mnew{direction:rtl}
.mnew>svg{direction:ltr; display:block}
.mk{display:inline-block; margin-right:12px}
.mkey{display:inline-block; width:12px; height:12px; margin:0 5px 0 0; vertical-align:-1px; border:1px solid var(--muted)}
"""


def esc(value) -> str:
    return "" if value is None else html.escape(str(value), quote=True)


def _n(count: int, one: str, many: str | None = None) -> str:
    return f"{count:,} {one if count == 1 else many or one + 's'}"


def month_label(key: str) -> str:
    return f"{_MONTHS[int(key[5:7]) - 1]} {key[:4]}"


def month_spans(keys: list[str], every: list[str]) -> str:
    """"Jan 2025 to Mar 2025, Jun 2025": consecutive months joined."""
    runs: list[list[str]] = []
    for key in keys:
        if runs and every.index(key) == every.index(runs[-1][1]) + 1:
            runs[-1][1] = key
        else:
            runs.append([key, key])
    return ", ".join(month_label(a) if a == b else f"{month_label(a)} to {month_label(b)}" for a, b in runs)


def place(seat: dict) -> str:
    state = STATES.get(seat.get("state"), seat.get("state") or "")
    if seat.get("chamber") != "house":
        return state
    district = seat.get("district")
    return f"{state}, at large" if district == 0 else state if district is None else f"{state}, district {district}"


def in_office(seat_end: str | None, as_of: str, horizon: str | None) -> str:
    if not horizon or as_of > horizon:
        return f"Our roster file stops at {horizon or 'no known date'}, so later seats are not confirmed"
    return f"In office on {as_of}" if (seat_end or "9999") > as_of else f"Left this seat on {seat_end}"


def _link(day: str, url: str, safe_url) -> str:
    url = safe_url(url)
    if not url or privacy.is_suppressed(url):
        return f'{esc(day)} <span class="faint">(link withheld for privacy)</span>'
    return f'<a href="{esc(url)}" rel="nofollow noopener">{esc(day)}</a>'


def _phrase(row: dict, slugs: set) -> str:
    text = f"&ldquo;{esc(row['p'])}&rdquo;"
    return f'<a href="../phrases/{esc(row["slug"])}.html">{text}</a>' if row["slug"] in slugs else text


def _folded(rows: list[str], noun: str) -> str:
    """The first SHOWN_FIRST rows, and the rest one click away."""
    out = f'<ul class="mrows">{"".join(rows[:SHOWN_FIRST])}</ul>'
    rest = rows[SHOWN_FIRST:]
    if rest:
        out += _details(f"Show {_n(len(rest), 'more ' + noun)}", f'<ul class="mrows">{"".join(rest)}</ul>')
    return out


def _details(summary: str, body: str) -> str:
    return f'<details class="method"><summary>{esc(summary)}</summary><div class="dbody">{body}</div></details>'


# --- the chart -------------------------------------------------------------------------------------
def month_chart(months: list[list], name: str) -> str:
    """Bars of releases per month, joint ones as the lighter top part. Months outside the seat are shaded."""
    peak = max([row[1] for row in months] or [0])
    top = next((t for t in AXIS_TOPS if t >= peak), peak)
    slot = max(26, min(34, 880 // max(1, len(months))))
    left, upper, plot = 40, 20, 170
    width, base = left + slot * len(months) + 10, upper + plot
    height = base + 40
    parts = [f'<svg class="mchart" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" '
             f'aria-label="Releases we hold from {esc(name)}, by month. The same numbers are in the table below.">']
    shade, lines, solo, both = [], [], [], []
    for value in (0, top // 2, top):
        y = f"{base - plot * value / top:g}"
        lines.append(f"M{left} {y}H{width - 10}")
        parts.append(f'<text class="a" x="{left - 7}" y="{float(y) + 4:g}">{value}</text>')
    words = []
    for i, (key, total, joint, seat) in enumerate(months):
        x = left + i * slot
        middle = f"{x + slot / 2:g}"
        if seat in ("out", "unknown"):
            shade.append(f"M{x} {upper}h{slot}v{plot}h-{slot}z")
        solo_h, joint_h = round(plot * (total - joint) / top, 1), round(plot * joint / top, 1)
        if total - joint:
            solo.append(f"M{x + 4} {base}v-{solo_h:g}h{slot - 8}v{solo_h:g}z")
        if joint:
            both.append(f"M{x + 4.5:g} {base - solo_h:g}v-{joint_h:g}h{slot - 9}v{joint_h:g}z")
        if total or seat in ("in", "part"):
            words.append(f'<text class="n" x="{middle}" y="{base - solo_h - joint_h - 5:g}">{total}</text>')
        words.append(f'<text x="{middle}" y="{base + 15}">{_MONTHS[int(key[5:7]) - 1][0]}</text>')
        if i == 0 or key.endswith("-01"):
            words.append(f'<text class="y" x="{x + 4}" y="{base + 31}">{key[:4]}</text>')
    for marks, look in ((shade, 'fill="var(--neutral-bg)"'), (lines, 'stroke="var(--grid)"'),
                        (solo, 'fill="var(--muted)"'), (both, 'fill="var(--panel)" stroke="var(--muted)"')):
        if marks:
            parts.append(f'<path d="{"".join(marks)}" {look}/>')
    return "".join([*parts, *words, f'<path d="M{left} {base}H{width - 10}" stroke="var(--axis)"/></svg>'])


_SEAT_WORD = {"in": "in office", "part": "in office part of the month", "out": "not in office",
              "unknown": "roster file does not cover all of it"}


def _months_section(record: dict) -> str:
    months = record["months"]
    rows = "".join(
        f'<tr><th scope="row">{month_label(key)}</th>'
        f'<td class="num">{total if total or seat in ("in", "part") else "&ndash;"}</td>'
        f'<td class="num">{joint if total else "&ndash;"}</td><td>{_SEAT_WORD[seat]}</td></tr>'
        for key, total, joint, seat in reversed(months))
    table = ('<div class="scroll"><table><thead><tr><th scope="col">Month</th><th scope="col" class="num">Releases'
             '</th><th scope="col" class="num">Of which joint</th><th scope="col">Seat</th></tr></thead>'
             f'<tbody>{rows}</tbody></table></div>')
    return (
        '<h2>Releases over time</h2><p>Releases we hold, by the month on the release. '
        f'{month_label(months[-1][0])} is counted through {esc(record["as_of"])}.</p>'
        '<div class="chartbox"><div class="scroll mnew" tabindex="0" role="region" aria-label="Monthly chart, scrolls sideways">'
        f'{month_chart(months, record["name"])}</div><p class="legend">'
        '<span class="mk"><span class="mkey" style="background:var(--muted)"></span>This office alone</span> '
        '<span class="mk"><span class="mkey" style="background:var(--panel)"></span>Joint with other offices</span> '
        '<span class="mk"><span class="mkey" style="background:var(--neutral-bg);border-color:var(--line)"></span>'
        'Not in office, or not confirmed</span></p></div>'
        '<p class="muted"><small>The top of each chart is the first of 10, 20, 50, 100, 200, 500 or 1,000 that fits '
        'that member&rsquo;s largest month. Bar heights on two members&rsquo; pages are therefore not on one scale.'
        f'</small></p>{_details("The same numbers in a table, newest first", table)}')


# --- the member page -------------------------------------------------------------------------------
def _coverage(record: dict) -> str:
    held, months = record["held"], record["months"]
    every = [row[0] for row in months]
    empty = [row[0] for row in months if not row[1] and row[3] in ("in", "part")]
    total, with_text = held["total"], held["total"] - held["headline_only"]
    if total:
        span = f'dated {esc(held["first"])}' + (f' to {esc(held["last"])}' if total > 1 else "")
        texts = ("We read its headline and text." if with_text else "We read only its headline.") if total == 1 else \
            f'We read the headline and text of {"all" if with_text == total else f"{with_text:,}"} of them.'
        lead = f'We hold <strong>{_n(total, "release")}</strong> from this member, {span}. {texts}'
    else:
        lead = '<strong>We hold no releases from this member.</strong> The rest of this page is empty for that reason.'
    aside = held["other_site"] + held["unlisted_site"]
    aside_text = "None" if not aside else (
        f'{aside:,}, not counted here. '
        f'{held["other_site"]:,} sat on another member&rsquo;s official site and {held["unlisted_site"]:,} on a '
        'site our roster does not list')

    def left_out(count: int, why: str) -> str:
        return f"{count:,}. {why}." if count else "None"
    rows = [
        ("Counted by headline only", left_out(
            held["headline_only"], "What our source gave as the text is empty, or is a sidebar, an address block or a list of "
            "other releases. We read the headline and nothing else")),
        ("Posted twice", left_out(
            held["reposted"], "Counted once above. The site posted the same text again within "
            f"{REPOST_DAYS} days under the same or nearly the same headline")),
        ("Joint releases", left_out(
            held["joint"], "The same or nearly the same text came from more than one office, or the offices named each "
            "other in the headline")),
        ("Reprints", left_out(held["syndicated"], "Counted as held, then left out of the phrases and topics below")),
        ("Website template posts", left_out(
            held["template"], "Not counted here. The same short post is on several members&rsquo; sites with only "
            "the names changed")),
        ("Dated outside the seat dates", left_out(
            held["outside_seat"], "Not counted here. The date on the release is before or after the time in office")),
        ("Not tied to this member&rsquo;s site", aside_text),
        ("Months in office with none held", month_spans(empty, every) if empty else "None"),
    ]
    note = ('<p class="muted"><small>A month with none means only that we hold none. Our source cannot say whether the '
            'office posted nothing or its releases were not captured. Sites of members who leave are often taken '
            'down before they can be read.</small></p>')
    if not record["site"]:
        note = ('<p class="banner">Our roster lists no official site for this member yet. We credit a release only when '
                'its site is listed, so some may be missing here. The <a href="index.html#unnamed">members page</a> '
                'counts the releases we could not credit to anyone.</p>') + note
    return (f'<h2>What we hold</h2><p>{lead} This page counts releases dated {esc(record["archive_start"])} through '
            f'{esc(record["as_of"])}.</p><dl class="kv">'
            + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows) + f"</dl>{note}")


def _seats(record: dict) -> str:
    rows = "".join(
        f'<tr><td class="md">{esc(s["start"]) if s["start"] else "before 2001"}</td><td class="md">{esc(s["end"]) if s["end"] else "no end listed"}</td>'
        f'<td>{CHAMBER.get(s["chamber"], esc(s["chamber"]))}, {esc(place(s))}</td>'
        f'<td>{esc(PARTY.get(s["party"], "Not listed"))}</td></tr>' for s in record["seats"])
    return ('<div class="scroll mseats"><table><thead><tr><th scope="col">From</th><th scope="col">Until</th>'
            '<th scope="col">Seat</th><th scope="col">Party</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div><p class="muted"><small>From our roster file, which covers terms from 2001 '
            'on, so earlier service can be missing. &ldquo;Before 2001&rdquo; means the member already held the seat then, '
            'and our file does not show when that began. Back-to-back terms in one seat are joined. An end date in the future is the '
            'scheduled end of the term.</small></p>')


_QUOTED = "A release can quote other people, so the words are not always the member&rsquo;s own."


def _repeated(record: dict, index: dict, slugs: set, safe_url) -> str:
    days, rows = index["repeat_min_days"], []
    shown = [row for row in record["repeated"] if not privacy.is_suppressed(row["p"])]
    # Newest use first. The data file is alphabetical, and a stable sort keeps that order within a day.
    for row in sorted(shown, key=lambda row: row["last"], reverse=True):
        links = "".join(_link(day, url, safe_url) for day, url in row["links"])
        rows.append(f'<li><div class="mp">{_phrase(row, slugs)}</div><div class="mm">{_n(row["releases"], "release")} '
                    f'on {_n(row["days"], "day")}, {esc(row["first"])} to {esc(row["last"])}</div>'
                    f'<div class="ml">{links}</div></li>')
    body = _folded(rows, "phrase") if rows else (
        f'<p>No phrase on our list is in this member&rsquo;s own releases on {days} or more different days.</p>')
    if len(rows) > SHOWN_FIRST:
        body = ('<div class="mlist-tools" id="ptools" hidden><label for="pfind">Find a phrase'
                '<input id="pfind" type="search" autocomplete="off"></label></div>'
                f'<p class="muted" id="pshown" aria-live="polite"></p><div id="plist">{body}</div>')
    count = f" There {'is' if len(rows) == 1 else 'are'} {len(rows):,}, the latest used first." if rows else ""
    return (
        '<h2>Phrases their releases repeat</h2>'
        f'<p>Phrases in this member&rsquo;s own releases on at least {days} different days.{count} '
        f'Joint releases and reprints are left out. {_QUOTED}</p>{body}'
        '<p class="muted"><small>We look only for phrases that already have a page here, which means at least three '
        'sources in one party used the phrase on the same day. So this is not everything the office repeats. We leave '
        'out pieces of sentences: a phrase is listed only if, across the whole archive, it usually stands on its '
        'own and does not run on into another word. We also leave out wording about the release or a '
        'bill&rsquo;s progress, job titles, dates and amounts. When two listed phrases overlap in the same releases, only the longer is '
        'shown. We remove site boxes and lists of other releases '
        'where we can detect them. Some may be missed, so a count can include a few words that are not part of the '
        'release. The links go to the first two days '
        'and the latest day where we can link them.</small></p>')


def _topics(record: dict, index: dict) -> str:
    counts = dict(record["topics"])
    total = record["held"]["total"] - record["held"]["syndicated"]
    rows = "".join(
        f'<tr><th scope="row" style="white-space:normal;text-transform:none;letter-spacing:0;font-size:14.5px;'
        f'color:var(--ink)">{esc(t["label"])}</th><td class="num">{counts.get(t["id"], 0):,}</td>'
        f'<td class="muted"><small>{esc(", ".join(t["seeds"]))}</small></td></tr>' for t in index["topics"])
    left_out = "".join(f' &ldquo;{esc(t["label"])}&rdquo; is left out for every member: {esc(t["why"])}'
                       for t in index["topics_left_out"])
    return (
        '<h2>Topics</h2>'
        f'<p>How many of {_n(total, "release")} (joint ones included, reprints left out) contain at least one of the '
        'words listed for a topic. One release can count for several topics.</p>'
        '<div class="banner"><strong>Do not compare two topics.</strong> Some word lists are broad and some are narrow, '
        'so a larger count can come from the list and not from the member. A word can also appear in passing or in '
        'another sense. The count says nothing about the position the member took.</div>'
        '<div class="scroll"><table><thead><tr><th scope="col">Topic</th><th scope="col" class="num">Releases</th>'
        f'<th scope="col">Words looked for</th></tr></thead><tbody>{rows}</tbody></table></div>'
        '<p class="muted"><small>Listed in the order of our published topic list. Whole words only, with or without a '
        f'closing s or es, in the headline or in the text we have after removing the site boxes and lists of other '
        f'releases we can detect.{left_out}</small></p>')


def member_body(record: dict, index: dict, slugs: set, safe_url) -> str:
    seat, site = record["seats"][-1], safe_url(record["site"])
    party = seat["party"]
    pill = f'<span class="pill {esc(party)}">{esc(PARTY[party])}</span>' if party in PARTY else ""
    official = f'<a href="{esc(site)}" rel="nofollow noopener">Official site</a>' if site else \
        '<span class="faint">No official site on file</span>'
    contact = (f' or write to <a href="mailto:{esc(config.CONTACT_EMAIL)}">{esc(config.CONTACT_EMAIL)}</a>'
               if config.CONTACT_EMAIL else "")
    return "".join([
        _ASSETS, f'<h1>{esc(record["name"])}</h1>',
        f'<div class="mhead">{pill}<span>{CHAMBER.get(seat["chamber"], "")}, {esc(place(seat))}</span>'
        f'<span>{esc(in_office(seat["end"], record["as_of"], record["roster_through"]))}</span>{official}</div>',
        _seats(record), _coverage(record), _months_section(record), _repeated(record, index, slugs, safe_url),
        _topics(record, index),
        '<h2>How to read this page</h2><ul class="tight">'
        '<li>Everything here is a count of press releases we hold. It is not a count of what the member said in '
        'speeches, interviews or posts.</li>'
        '<li>A phrase or topic word counts wherever it is in the release, also inside a quote from a colleague, a '
        'group or an opponent.</li>'
        '<li>We do not say who used a phrase first. Our archive has gaps, so we could not stand behind it.</li>'
        '<li>Using a phrase does not show where it came from, or that anyone agreed to use it.</li>'
        '<li>Every member has this same page, with the same sections, order and cutoffs.</li>'
        '<li>We credit a release to a member only when it sits on a site our roster lists for that member.</li>'
        '<li>Phrases are shown the way our archive stores them: lower case, without punctuation. '
        'A hyphen makes a different phrase, so &ldquo;cost-of-living&rdquo; is not counted under &ldquo;cost '
        'of living&rdquo;. Text after a closing ### is not read for phrases.</li>'
        f'<li>We check this page every {index["refresh_days"]} days, and when this member takes, leaves or changes a '
        'seat. We rewrite it when our record of this member changes. The date of '
        'the last check is on the <a href="index.html">members page</a>.</li></ul>'
        f'<p class="mfix">Found an error? <a href="{esc(config.REPO_URL)}/issues/new">Open a correction report</a>{contact}. '
        'Corrections are logged in public on the <a href="../corrections/index.html">Corrections</a> page.</p>'
        '<p class="mback"><a href="index.html">&larr; All members</a></p>',
    ])


# --- the list --------------------------------------------------------------------------------------
SCRIPT = """(function () {
  function all(node) { return Array.prototype.slice.call(node); }
  function members() {
    var tools = document.getElementById("mtools"), list = document.getElementById("mlist");
    if (!tools || !list) return;
    var shown = document.getElementById("mshown"), rows = all(list.children), pick = {};
    ["party", "state", "chamber", "sort"].forEach(function (k) { pick[k] = document.getElementById("m" + k); });
    rows.forEach(function (r, i) { r.setAttribute("data-i", i); });
    function draw() {
      var n = 0, by = pick.sort.value;
      rows.slice().sort(function (a, b) {
        var s = by === "state" ? a.getAttribute("data-place").localeCompare(b.getAttribute("data-place")) : 0;
        return s || a.getAttribute("data-i") - b.getAttribute("data-i");
      }).forEach(function (r) {
        var ok = ["party", "state", "chamber"].every(function (k) {
          return !pick[k].value || r.getAttribute("data-" + k) === pick[k].value; });
        r.hidden = !ok; n += ok ? 1 : 0; list.appendChild(r);
      });
      shown.textContent = "Showing " + n + " of " + rows.length + " members.";
    }
    Object.keys(pick).forEach(function (k) { pick[k].addEventListener("change", draw); });
    tools.hidden = false; draw();
  }
  function phrases() {
    var tools = document.getElementById("ptools"), list = document.getElementById("plist");
    if (!tools || !list) return;
    var find = document.getElementById("pfind"), shown = document.getElementById("pshown");
    var rows = all(list.querySelectorAll("li")), fold = list.querySelector("details");
    find.addEventListener("input", function () {
      var want = find.value.trim().toLowerCase(), n = 0;
      rows.forEach(function (r) {
        var ok = r.querySelector(".mp").textContent.toLowerCase().indexOf(want) >= 0;
        r.hidden = !ok; n += ok ? 1 : 0;
      });
      if (fold) fold.open = !!want;
      shown.textContent = want ? "Showing " + n + " of " + rows.length + " phrases." : "";
    });
    tools.hidden = false;
  }
  members(); phrases();
})();
"""
_ASSETS = '<link rel="stylesheet" href="members.css"><script defer src="members.js"></script>'


def _select(name: str, label: str, options: list[tuple[str, str]]) -> str:
    return (f'<label for="m{name}">{label}<select id="m{name}" autocomplete="off">'
            + "".join(f'<option value="{esc(v)}">{esc(t)}</option>' for v, t in options) + "</select></label>")


def index_body(index: dict) -> str:
    as_of, horizon, rows = index["seats_as_of"], index["roster_through"], []
    for m in index["members"]:
        state = STATES.get(m["state"], m["state"])
        left = "" if (m["end"] or "9999") > as_of or not horizon or as_of > horizon else f' &middot; left {esc(m["end"])}'
        rows.append(f'<li data-party="{esc(m["party"])}" data-state="{esc(m["state"])}" data-place="{esc(state)}" '
                    f'data-chamber="{esc(m["chamber"])}"><div class="mp"><a href="{esc(m["bioguide"])}.html">'
                    f'{esc(m["name"])}</a></div><div class="mm">{esc(PARTY.get(m["party"], "Party not listed"))} '
                    f'&middot; {esc(state)} &middot; {CHAMBER.get(m["chamber"], "")}{left}</div></li>')
    places = sorted({(m["state"], STATES.get(m["state"], m["state"])) for m in index["members"]}, key=lambda p: p[1])
    unnamed = index["unnamed"]
    sites = ", ".join(f"{esc(site)} ({n:,})" for site, n in unnamed["sites"].items())
    stale = (f'<p class="banner">Our roster file stops at {esc(horizon)}. Seats after that date are not confirmed, and '
             'members who took office later are not listed yet.</p>' if not horizon or as_of > horizon else "")
    return "".join([
        _ASSETS, '<h1>Members</h1>',
        f'<p class="subhead">One page for each of the {len(rows):,} people who have held a seat in Congress since '
        f'{esc(config.STAGE1_EPOCH)}: the press releases we hold, the phrases in them, and what is missing.</p>',
        stale, '<p>Every page has the same sections, order and cutoffs. Party, state and chamber here are from each '
        'member&rsquo;s latest seat. The list is alphabetical by family name.</p>',
        '<div class="mlist-tools" id="mtools" hidden>',
        _select("party", "Party", [("", "All"), *((p, PARTY[p]) for p in config.ALL_PARTIES)]),
        _select("state", "State or territory", [("", "All"), *places]),
        _select("chamber", "Chamber", [("", "Both"), *CHAMBER.items()]),
        _select("sort", "Order", [("name", "Name"), ("state", "State")]),
        '</div><p class="muted" id="mshown" aria-live="polite"></p>',
        f'<ul class="mrows" id="mlist">{"".join(rows)}</ul>',
        f'<h2 id="unnamed">What is on nobody&rsquo;s page</h2><p>{_n(unnamed["releases"], "release")} in the archive '
        f'{"has" if unnamed["releases"] == 1 else "have"} no member we could confirm, so no page counts '
        f'{"it" if unnamed["releases"] == 1 else "them"}. {"Their sites: " + sites + "." if sites else ""}</p>',
        f'<h2>How current this is</h2><p>Last checked with releases dated through {esc(index["as_of"])}. We check every '
        f'{index["refresh_days"]} days. When someone takes, leaves or changes a seat, we update that member&rsquo;s page the same day. '
        'We rewrite a page only when our record of that member changes, so its own date can be earlier. The archive starts '
        f'{esc(index["archive_start"])}.</p>',
    ])


def write_pages(out: Path, derived: Path, *, page, safe_url, slugs: set) -> list[str]:
    """Write the pages and return their paths for the sitemap. One unreadable record costs one page. Every page
    is rendered before the first is written, so a failure leaves yesterday's pages whole."""
    try:
        index = json.loads((derived / DIRNAME / "index.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"[members] no readable index, nothing written (skip-and-log): {type(error).__name__}")
        return []
    made: dict[str, str] = {}
    for member in index["members"]:
        path = f"{DIRNAME}/{member['bioguide']}.html"
        try:
            record = json.loads((derived / DIRNAME / f"{member['bioguide']}.json").read_text(encoding="utf-8"))
            made[path] = page(f"OnScript · {record['name']}", member_body(record, index, slugs, safe_url), depth=1, path=path,
                        description=f"Press releases we hold from {record['name']}: counts by month, phrases and "
                                    "topics, with links and gaps.")
        except privacy.PrivacyGateError:
            raise
        except Exception as error:
            print(f"[members] {member['bioguide']} skipped (skip-and-log): {type(error).__name__}")
            continue
    if not made:
        return []
    index["members"] = [m for m in index["members"] if f"{DIRNAME}/{m['bioguide']}.html" in made]
    path = f"{DIRNAME}/index.html"
    made[path] = page(
        "OnScript · Members", index_body(index), depth=1, path=path,
        description="A page for every member of Congress since January 2025: the press releases we hold, with gaps shown.")
    (out / DIRNAME).mkdir(parents=True, exist_ok=True)
    for name, text in {f"{DIRNAME}/members.css": STYLE, f"{DIRNAME}/members.js": SCRIPT, **made}.items():
        (out / name).write_text(text, encoding="utf-8")
    return list(made)
