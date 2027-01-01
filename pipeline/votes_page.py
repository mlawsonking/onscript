"""The public pages of words beside votes: one per bill, and an index. Pure: the caller passes the records.

Rendered only when FEATURES["words_beside_votes"] is on. Every string from a release or an official file is
escaped here. Nothing is ranked: bills go by number, votes by date, members by surname, releases by date.
"""
from __future__ import annotations

import html
import re
from datetime import date

FOLDER = "votes"
SHOWN_POSITIONS, SHOWN_RELEASES = 3, 2
CHAMBER = {"house": "House", "senate": "Senate"}
STAGE_VOTE = "Amendment or procedure"
# Words that make a question plainly one about an amendment or about procedure. A question with none of them, or one
# about concurring with the other chamber, gets no label: the official wording stands alone.
_STAGE = ("recommit", "commit", "amendment", "amdt", "cloture", "proceed", "table", "waive", "adjourn", "recess", "consideration",
          "previous question", "point of order", "appeal", "decision of the chair", "discharge", "reconsider", "postpone", "instruct",
          "germane", "retaining")
# What a stage vote was about, in plain words. The first match wins. "before" fits a step that comes ahead of the vote
# on the bill; the rest only say what the vote was not.
_BEFORE, _NOT_IT = "a step before the vote on the {noun}", "not a vote on the {noun} itself"
_STAGE_WORDS = (
    (r"cloture.*\bproceed", "on ending debate about taking up the {noun}", _BEFORE),
    (r"cloture.*(?:amdt|amendment)", "on ending debate on an amendment", _NOT_IT),
    (r"cloture", "on ending debate", _BEFORE),
    (r"\btable\b", "on setting a proposal aside", _NOT_IT),
    (r"\bwaive\b", "on setting a budget rule aside", _NOT_IT),
    (r"point of order|decision of the chair|appeal|germane", "on a point of procedure", _NOT_IT),
    (r"\bproceed\b|consideration", "on taking up the {noun}", _BEFORE),
    (r"\bdischarge\b", "on taking the {noun} out of committee", _BEFORE),
    (r"\brecommit\b|\bcommit\b", "on sending the {noun} to committee", _NOT_IT),
    (r"\binstruct\b", "on instructions to negotiators", _NOT_IT),
    (r"adjourn|recess", "on taking a break", _NOT_IT),
    (r"retaining", "on keeping one part of the {noun}", _NOT_IT),
    (r"amendment|amdt", "on an amendment", _NOT_IT),
)
ABSENT = {
    "not_yet_seated": "Not yet in office on {days}.",
    "no_longer_seated": "No longer in office on {days}.",
    "not_seated": "Not in office on {days}.",
    "nonvoting": "Holds a nonvoting seat. The House file does not list this member on {days}.",
    "not_listed": "The official file does not list this member on {days}.",
}

STYLE = """<style>
.wv-lede{font-size:18px;line-height:1.5;margin:4px 0 14px;max-width:46em;overflow-wrap:anywhere}
.wv-votes{list-style:none;margin:14px 0;padding:0;border:1px solid var(--line);border-radius:8px;background:var(--panel)}
.wv-votes li{display:grid;grid-template-columns:minmax(150px,200px) 1fr;gap:4px 18px;padding:12px 16px;border-top:1px solid var(--line)}
.wv-votes li:first-child{border-top:0}.wv-votes li:target{background:var(--mark-bg)}
.wv-when{font-weight:700;font-size:14.5px}.wv-when small{display:block;font-weight:400;color:var(--muted)}
.wv-q{font-size:15.5px;overflow-wrap:anywhere}.wv-sub{font-size:13px;color:var(--muted);margin-top:3px;overflow-wrap:anywhere}
.wv-stage{display:inline-block;font-size:11.5px;color:var(--muted);border:1px solid var(--line);border-radius:9px;padding:0 7px;margin-top:4px}
table.wv{table-layout:fixed}table.wv td{vertical-align:top;padding:14px 12px 14px 0}table.wv th{padding-left:0}
table.wv tr:hover td{background:none}
table.wv .c1{width:23%}table.wv .c2{width:31%}
.wv-name{font-weight:700;overflow-wrap:anywhere}.wv-seat{font-size:13px;color:var(--muted)}
ul.wv-l{list-style:none;margin:0;padding:0}ul.wv-l>li+li{margin-top:9px}
.wv-cast{font-weight:700}
.wv-other{margin-top:12px;padding-top:10px;border-top:1px dashed var(--line);font-size:14px;line-height:1.45;overflow-wrap:anywhere}
.wv-oh{font-size:12.5px;color:var(--muted);margin-bottom:6px}.wv-other ul.wv-l>li+li{margin-top:7px}
.wv-title{font-size:15px;line-height:1.4;overflow-wrap:anywhere}
details.wv-more{margin-top:9px;font-size:14px}details.wv-more summary{cursor:pointer;color:var(--blue)}
details.wv-more ul{margin-top:8px}
table.wv-index td:first-child{white-space:nowrap;font-weight:700}table.wv-index .wv-day{white-space:nowrap}
table.wv-index td{vertical-align:top;overflow-wrap:anywhere}
@media(max-width:640px){
 .wv-votes li{grid-template-columns:1fr;padding:12px}
 table.wv,table.wv tbody,table.wv tr,table.wv td{display:block;width:auto}
 table.wv thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
 table.wv tr{border:1px solid var(--line);border-radius:8px;background:var(--panel);padding:12px 14px;margin:0 0 12px}
 table.wv td,table.wv .c1,table.wv .c2{border:0;padding:0;width:auto}table.wv td+td{margin-top:12px}
 table.wv td[data-h]:before{content:attr(data-h);display:block;font-size:11.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--faint);margin-bottom:4px}
 table.wv-index,table.wv-index tbody{display:block}table.wv-index thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
 table.wv-index tr{display:grid;grid-template-columns:1fr auto auto;gap:2px 14px;padding:11px 0;border-top:1px solid var(--line)}
 table.wv-index td{border:0;padding:0}table.wv-index td:nth-child(2){grid-column:1/-1;grid-row:2;font-size:15px}
 table.wv-index td:nth-child(3){display:none}
 table.wv-index td.num{font-size:13px;color:var(--muted)}table.wv-index td[data-w]:after{content:" " attr(data-w)}
}
</style>"""


def esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def day_words(day: str) -> str:
    value = date.fromisoformat(day)
    return f"{value.strftime('%B')} {value.day}, {value.year}"


def day_short(day: str) -> str:
    value = date.fromisoformat(day)
    return f"{value.strftime('%b')} {value.day}, {value.year}"


def _plural(count: int, one: str, many: str | None = None) -> str:
    return f"{count:,} {one if count == 1 else many or one + 's'}"


def _word(count: int, one: str) -> str:
    return one if count == 1 else one + "s"


def _link(url: str, text: str) -> str:
    """`text` is already escaped. Only web addresses become links."""
    url = str(url or "").strip()
    return f'<a href="{esc(url)}" rel="noopener">{text}</a>' if url.lower().startswith(("https://", "http://")) else text


def vote_name(vote: dict) -> str:
    return f"{CHAMBER[vote['chamber']]} {vote['number']}"


def _adds(vote: dict) -> bool:
    """Does the Senate's longer description say anything the printed question does not?"""
    words = lambda text: set(re.findall(r"[a-z0-9]+", (text or "").lower())) - {"to", "the"}  # noqa: E731
    return bool(words(vote.get("described")) - words(vote["question"]))


def _asked(vote: dict) -> str:
    asked = vote["question"].lower()
    if asked.startswith("on the motion") and not re.match(r"on the motion \(?(?:motion )?to ", asked):
        asked += " " + (vote.get("described") or "").lower()     # the Senate prints the motion itself in the description
    return asked


def stage_words(vote: dict, noun: str = "bill") -> str:
    """"on ending debate (a step before the vote on the bill)" for a stage vote, "" for any other."""
    if not is_stage_vote(vote):
        return ""
    asked = _asked(vote)
    if "cloture" in asked:
        asked += " " + (vote.get("described") or "").lower()     # what debate was to end on
    for pattern, words, note in _STAGE_WORDS:
        if re.search(pattern, asked):
            return f"{words} ({note})".replace("{noun}", noun)
    return f"on a step in procedure ({_NOT_IT})".replace("{noun}", noun)


def plain_words(vote: dict, noun: str = "bill") -> str:
    """What was voted on, in plain words. A question none of these fit keeps the official wording."""
    stage = stage_words(vote, noun)
    if stage:
        return stage
    asked = _asked(vote)
    if "concur" in asked:
        further = " with further changes" if re.search(r"with (?:an )?amendment", asked) else ""
        return f"on accepting the other chamber's changes to the {noun}{further}"
    if "veto" in asked or "objections of the president" in asked:
        return f"on passing the {noun} over the President's veto"
    if re.search(r"\bpassage\b|\bpass\b|on the joint resolution", asked):
        return f"on passing the {noun}"
    return vote["question"]


def is_stage_vote(vote: dict) -> bool:
    """True when the official wording is plainly about an amendment or procedure. Anything else gets no label."""
    asked = _asked(vote)
    if "cloture" in asked:
        return True
    return "concur" not in asked and "conference report" not in asked and any(
        re.search(rf"\b{word}\b", asked) for word in _STAGE)


# --- one bill ------------------------------------------------------------------------------------------

def _official_vote(vote: dict, show_title: bool) -> str:
    totals = vote["totals"]
    counted = f"{totals['yes']} to {totals['no']}"
    if totals["present"]:
        counted += f", {totals['present']} present"
    if totals["not_voting"]:
        counted += f", {totals['not_voting']} not voting"
    amendment = f"<div class='wv-sub'>Amendment: {esc(vote['amendment'])}</div>" if vote.get("amendment") else ""
    described = f"<div class='wv-sub'>{esc(vote['described'])}</div>" if _adds(vote) else ""
    title = f"<div class='wv-sub'>Title printed on this vote: {esc(vote['title'])}</div>" if show_title and vote.get("title") else ""
    return (f'<li id="{esc(vote["id"])}"><div class="wv-when">{esc(vote_name(vote))}<small>{day_words(vote["date"])}</small></div>'
            f'<div><div class="wv-q">{esc(vote["question"])}</div>{described}{amendment}{title}'
            f'<div class="wv-sub">{esc(vote["result"])}, {counted}. {_link(vote["url"], "Official record")}</div>{_stage(vote)}</div></li>')


def _seat(member: dict) -> str:
    seats = [(f"{esc(p)}-{esc(s)}" if s else esc(p), since) for p, s, since in member["seats"]]
    if not seats:
        return ""
    first = seats[0][0]
    return first + "".join(f"; {seat} on {day_words(since)}" for seat, since in seats[1:])


def _stage(vote: dict) -> str:
    return f"<div><span class='wv-stage'>{STAGE_VOTE}</span></div>" if is_stage_vote(vote) else ""


def _position(vote: dict, position: str, noun: str) -> str:
    """One recorded position. It never appears without the question it answered. On a stage vote the words beside the
    position say what the vote was on, so it cannot be read as a vote on the bill."""
    stage = stage_words(vote, noun)
    return (f'<li><span class="wv-cast">{esc(position)}</span>{" " + esc(stage) if stage else ""}<div class="wv-sub">{esc(vote["question"])}<br>'
            f'<a href="#{esc(vote["id"])}">{esc(vote_name(vote))}</a>, {day_words(vote["date"])}</div></li>')


def _vote_list(rows: list[tuple[dict, str]]) -> str:
    """Votes on the measure itself first and always in view, then the ones on amendments and procedure, each part in
    date order. More than SHOWN_POSITIONS of the second kind fold behind a count. Only the kind of vote decides,
    never the position. `rows` are (vote, its list item)."""
    listed = lambda items: '<ul class="wv-l">' + "".join(items) + "</ul>" if items else ""  # noqa: E731
    itself = [item for vote, item in rows if not is_stage_vote(vote)]
    steps = [item for vote, item in rows if is_stage_vote(vote)]
    if len(steps) <= SHOWN_POSITIONS:
        return listed(itself + steps)
    return listed(itself) + (f'<details class="wv-more"><summary>{len(steps)} on amendments or procedure</summary>'
                             f"{listed(steps)}</details>")


def _positions(group: dict, votes: list[dict], noun: str = "bill") -> str:
    cast = [(votes[at], position) for at, position in group["positions"]]
    parts = []
    if cast:
        parts.append(_vote_list([(vote, _position(vote, position, noun)) for vote, position in cast]))
    absent = group.get("absent") or {}
    for why, wording in ABSENT.items():
        if absent.get(why):
            days = sorted({votes[at]["date"] for at in absent[why]})
            listed = " or ".join(day_words(d) for d in days) if len(days) < 3 else f"the days of {_plural(len(absent[why]), 'vote')}"
            parts.append(f'<div class="wv-sub">{wording.format(days=listed)}</div>')
    parts.append(_others(group, votes, noun))
    return "".join(parts)


def _other(vote: dict, position: str, text: str | None, noun: str) -> str:
    on = f", on {'an earlier' if text == 'earlier' else 'a later'} text" if text else ""
    return (f'<li><span class="wv-cast">{esc(position)}</span> {esc(plain_words(vote, noun))}{on}'
            f'<div class="wv-sub">{day_words(vote["date"])}, {_link(vote["url"], esc(vote_name(vote)))}</div></li>')


def _others(group: dict, votes: list[dict], noun: str) -> str:
    """Every other position on the record for this member and bill, with no comment, laid out like the list above it."""
    rows = [(votes[at], position, text) for at, position, text in group.get("others") or ()]
    if not rows:
        return ""
    return (f'<div class="wv-other"><div class="wv-oh">Other recorded votes by this member on this {noun}</div>'
            + _vote_list([(row[0], _other(*row, noun)) for row in rows]) + "</div>")


def _release(row: dict) -> str:
    when = f'<div class="wv-sub">{day_words(row["date"])}'
    if row.get("withheld"):
        return f"<li>{when}. Title and link not shown, for privacy.</div></li>"
    notes = ""
    if row.get("joint"):
        notes += " &middot; joint release"
    if row.get("bills_named"):
        notes += f" &middot; prints {row['bills_named']} different bill numbers"
    return f'<li>{when}{notes}</div><div class="wv-title">{_link(row["url"], esc(row["title"] or "Untitled release"))}</div></li>'


def _releases(group: dict) -> str:
    rows = group["releases"]
    shown = '<ul class="wv-l">' + "".join(_release(r) for r in rows[:SHOWN_RELEASES]) + "</ul>"
    if len(rows) > SHOWN_RELEASES:
        rest = rows[SHOWN_RELEASES:]
        shown += (f'<details class="wv-more"><summary>{_plural(len(rest), "more release")}</summary><ul class="wv-l">'
                  + "".join(_release(r) for r in rest) + "</ul></details>")
    return shown


def bill_body(record: dict) -> str:
    votes, members = record["votes"], record["members"]
    titles = list(dict.fromkeys(v["title"] for v in votes if v.get("title")))
    releases = sum(len(g["releases"]) for m in members for g in m["groups"])
    without = record["voted_without_release"]
    noun = "joint resolution" if "jres" in record["bill"] else "bill"
    lede = f'<p class="wv-lede">{esc(titles[-1])}</p>' if titles else ""
    many = " More than one title was printed over time, so each vote shows its own." if len(titles) > 1 else ""
    rows = "".join(
        f'<tr><td class="c1"><div class="wv-name">{esc(m["name"])}</div><div class="wv-seat">{_seat(m)}</div></td>'
        f'<td class="c2" data-h="Recorded votes">{_positions(g, votes, noun)}</td>'
        f'<td data-h="Own releases that print {esc(record["label"])}">{_releases(g)}</td></tr>' for m in members for g in m["groups"])
    return f"""{STYLE}
<p class="muted"><a href="index.html">All bills</a></p>
<h1>{esc(record["label"])}: words beside votes</h1>
{lede}
<p>This page puts two public records next to each other: the official roll calls on {esc(record["label"])}, and the releases on
members' own official sites that print that number. It draws no conclusion from either one.</p>
<p>Only roll call votes are shown. Congress also decides by voice vote or unanimous consent, and no one's position is recorded then.
Those votes are not shown here. Only releases dated within {record["window_days"]} days of a roll call in the member's own chamber are
listed, each next to the roll calls it was near.</p>
<p class="muted">{_plural(len(votes), "official vote")} &middot; <a href="#members">{_plural(len(members), "member")} with a release near
a vote</a> &middot; {_plural(releases, "release")}</p>
<h2>Official votes</h2>
<p class="subhead">Each vote was on the question shown, in the official wording. A vote on an amendment or on procedure is not a vote on
the final bill.{many}</p>
<ul class="wv-votes">{"".join(_official_vote(v, len(titles) > 1) for v in votes)}</ul>
<h2 id="members">Members with a release near a vote on {esc(record["label"])}</h2>
<p class="subhead">In order of surname. A member with releases near votes at different times has a row for each time. Party and state are as printed on the roll call, or as the roster lists them on the release
date when there is no vote. Votes on the {noun} itself come first, then votes on amendments and
procedure, each in date order. Releases are in date order. The dates are only dates: this page does not say that a release was about a
vote, or that one led to the other. Under the votes near a release are the member's other recorded votes on this {noun}, whatever their
date. An earlier or later text means earlier or later than the text of the last vote near the release, when roll calls show a change.</p>
<table class="wv"><thead><tr><th scope="col" class="c1">Member</th><th scope="col" class="c2">Recorded votes</th>
<th scope="col">Own releases that print the number</th></tr></thead><tbody>{rows}</tbody></table>
<p>{_plural(without, "other member")} voted on at least one of these questions and {"is" if without == 1 else "are"} not listed.</p>
{missing()}
{limits()}"""


def missing() -> str:
    """Why a release can be missing. Our own rules are most of the reasons, so they are said first."""
    return """<h2>When a release is missing</h2>
<p>A release that is missing here means nothing about the member. It can be missing because:</p>
<ul class="tight">
<li>one of our own rules left it out: the number is not printed, or neither the number nor the bill's exact official name is in the
headline or first paragraph; it is dated more than 7 days from a roll call in the member's own chamber; a roll call shows that the bill's text
changed between the release and the vote; it says the bill is inside another bill; it is a second copy of a release; it reads as a news article or a column; it ties the number to another act or an earlier Congress; or it is not
on the member's own official site;</li>
<li>our rules made a mistake, which they sometimes do;</li>
<li>our archive did not capture it, or captured only part of the page;</li>
<li>the office published nothing with the bill's number.</li>
</ul>
<p>We cannot tell which reason applies to a member.</p>
<p><strong>The gaps are not even between the parties.</strong> When we tested this, releases about a bill that do not print its number were more
common from one party's offices than from the other's. So do not compare how many members or releases of each party are listed
here. An AI read the releases in that test, not a person.</p>"""


def limits() -> str:
    return """<h2>How releases are matched</h2>
<ul class="tight">
<li>A release counts only when it prints the bill's own type and number. A bill's name alone does not count, so some releases about a
bill are missing here.</li>
<li>The number, or the bill's exact official name, must be in the release's headline or first paragraph. A bill named only further down
or in a list of bills does not count.</li>
<li>The release must be dated within 7 days of a roll call on the bill in the member's own chamber.</li>
<li>When a roll call shows that the bill's text changed between a release and a vote, the two are not shown together, whichever came
first. That covers an amendment adopted by roll call in either chamber, and passage by the second chamber with changes. We cannot
see a change made by voice vote, in committee, through a House rule, or as part of a motion to suspend the rules, because it has no
roll call of its own. A release and a vote on either side of such a change can still be shown together, and the page does not say
that the text differed.</li>
<li>When a release says the bill is inside another numbered bill, or passed as part of one, it is left out for this bill. It can
still be listed for the other one.</li>
<li>When an office posted the same release twice, it is listed once, by its first date.</li>
<li>Voice votes and unanimous consent leave no record of each member's position, so they are not shown.</li>
<li>A House bill and its Senate companion have different numbers. They are never treated as one bill.</li>
<li>Bill numbers start over with each Congress. When the words around a number say the bill is from an earlier Congress or from a
state legislature, that number is left out for that release.</li>
<li>When a release ties the number to the name of an act that is not a name we know for the bill, that release is left out.</li>
<li>Congress can replace the text of a bill with a different law and keep the number. When we see signs of that, or cannot rule it
out, the whole bill is left out and listed on the <a href="index.html">index</a>. Our signs can miss a case.</li>
<li>A release is listed under a member only when it is on that member's own official site. Releases from party leadership sites are left
out. So are news articles, op-eds and columns copied onto an office's site, when the headline or text shows
it.</li>
<li>Votes come from the House Clerk and the Senate. Each one was added up again and matched its official totals.</li>
<li>The archive starts on January 1, 2025. These pages cover the 119th Congress only.</li>
</ul>"""


# --- the index -------------------------------------------------------------------------------------------

def _left_out(index: dict) -> str:
    rows = index.get("left_out") or []
    if not rows:
        return ""
    return f"""<h2 id="left-out">Left out: the text became a different law, or may have</h2>
<p>Congress can replace the whole text of a bill and keep its number. A release and a vote could then stand side by side about two
different laws. {_plural(len(rows), "bill")} with a vote and a release {"is" if len(rows) == 1 else "are"} left out for that reason:
{", ".join(esc(row["label"]) for row in rows)}.</p>"""


def index_body(index: dict) -> str:
    bills = index["bills"]
    rows = "".join(
        f'<tr><td><a href="{esc(b["bill"])}.html">{esc(b["label"])}</a></td><td>{esc(b["title"])}</td>'
        f'<td class="wv-day">{day_short(b["last_vote"])}</td><td class="num" data-w="{_word(b["house_votes"] + b["senate_votes"], "vote")}">'
        f'{b["house_votes"] + b["senate_votes"]}</td>'
        f'<td class="num" data-w="{_word(b["members"], "member")}">{b["members"]}</td></tr>' for b in bills)
    out = len(index.get("left_out") or [])
    left = f' &middot; <a href="#left-out">{_plural(out, "bill")} left out</a>' if out else ""
    through = index["votes_through"]
    dates = " and ".join(f"{CHAMBER[c]} votes through {day_words(d)}" for c, d in sorted(through.items()) if d)
    return f"""{STYLE}
<h1>Words beside votes</h1>
<p class="wv-lede">How each member is recorded on a bill, next to that member's own releases that print the bill's number.</p>
<p>Only roll call votes are shown, not votes taken without one, and only releases dated within {index["window_days"]} days of a roll call.</p>
<p>Both columns are public records. These pages put them side by side and draw no conclusion.</p>
<p class="muted">119th Congress &middot; {_plural(index["roll_calls"], "official roll call")} on {_plural(index["bills_voted_on"], "bill")}
and joint resolutions &middot; {len(bills):,} of them have a page here{left} &middot; {dates}</p>
<h2>Bills</h2>
<p class="subhead">In order of bill number. The title is the one printed on the latest roll call.</p>
<table class="wv-index"><thead><tr><th scope="col">Bill</th><th scope="col">Title</th><th scope="col">Latest vote</th>
<th scope="col" class="num">Votes</th><th scope="col" class="num">Members</th></tr></thead><tbody>{rows}</tbody></table>
<p class="muted"><small>Votes counts the official roll calls on the bill. Members counts those with at least one release
near a vote.</small></p>
{_left_out(index)}
{missing()}
{limits()}"""
