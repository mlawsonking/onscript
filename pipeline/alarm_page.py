"""The event alarm's public face: the page of its measured record, and its entries in alerts/feed.xml.

Rendered only when FEATURES["event_alarm"] is on. The page leads with what the test measured, passes and failures
alike (docs/06 IX), from evaluation/alarm/record.json. Pure: the caller passes the record and the log.
"""
from __future__ import annotations

import html
from collections import Counter

from . import config

PATH = "alarm.html"
RECORD_PATH = config.REPO_ROOT / "evaluation" / "alarm" / "record.json"
SHOWN_ALARMS = 50
STATUS_WORDS = {"alarm": "alarm", "held": "held, comparison days missing", "quiet": "no alarm",
                "not_measured": "too few releases to say", "not_judged": "not judged"}


def _words(row: dict) -> str:
    released = row["offices_released"]
    parts = [f"\u201c{word['word']}\u201d ({word['offices']['D']} of {released['D']} Democratic offices, "
             f"{word['offices']['R']} of {released['R']} Republican offices)" for word in row["words"]]
    if row["new_words_withheld"]:
        count = row["new_words_withheld"]
        parts.append(f"{count} more word{'' if count == 1 else 's'} not shown because "
                     f"{'it' if count == 1 else 'they'} may be a name")
    return "; ".join(parts)


def body(record: dict, log: dict) -> str:
    esc = html.escape
    out = ["<h1>Event alarm</h1>",
           f"<p>{esc(record['definition'])}</p>",
           "<p>It describes the day it sounds on. It predicts nothing, names no cause, and does not say that "
           "anyone coordinated.</p>",
           "<h2>Measured record</h2>", f"<p>{esc(record['summary'])}</p>",
           "<table><thead><tr><th>Mark set before the test</th><th>Needed</th><th>Measured</th><th>Result</th>"
           "</tr></thead><tbody>"]
    for mark in record["marks"]:
        out.append(f"<tr><td>{esc(mark['what'])}</td><td>{esc(mark['needed'])}</td><td>{esc(mark['measured'])}</td>"
                   f"<td>{'passed' if mark['passed'] else 'failed'}</td></tr>")
    out.append("</tbody></table><h2>What it cannot see</h2><ul>")
    out += [f"<li>{esc(line)}</li>" for line in record["limits"]]
    out.append("</ul><h2>Alarms</h2>")
    alarms = list(reversed(log.get("alarms") or []))
    if alarms:
        out.append("<table><thead><tr><th>Day</th><th>Result</th><th>Words</th></tr></thead><tbody>")
        for row in alarms[:SHOWN_ALARMS]:
            out.append(f"<tr><td><a href=\"day/{esc(row['day'])}.html\">{esc(row['day'])}</a></td>"
                       f"<td>{STATUS_WORDS[row['status']]}</td><td>{esc(_words(row))}</td></tr>")
        out.append("</tbody></table>")
    else:
        out.append("<p>No alarm has sounded since it was switched on.</p>")
    counts = Counter((log.get("days") or {}).values())
    if counts:
        listed = "; ".join(f"{STATUS_WORDS[key]}: {counts[key]}" for key in STATUS_WORDS if counts[key])
        out.append(f"<p>Days since it was switched on, through {esc(log['through'])}. {listed}.</p>")
    out.append('<p>Alarms are also in the <a href="alerts/feed.xml">alerts feed</a>. The method, the events it was '
               f'tested on and the full results are in the <a href="{esc(config.REPO_URL)}/tree/main/evaluation/alarm">'
               "repository</a>.</p>")
    return "".join(out)


def feed_entries(log: dict, site_url: str) -> list[str]:
    """One entry per alarm. A held alarm did not sound, so it is on the page and not in the feed."""
    entries = []
    for row in reversed(log.get("alarms") or []):
        if row["status"] != "alarm":
            continue
        day = html.escape(row["day"])
        entries.append(f"<entry><title>Event alarm: {day}</title><id>urn:onscript:alarm:{day}</id>"
                       f"<link href=\"{html.escape(site_url)}/{PATH}\"/><updated>{day}T00:00:00Z</updated>"
                       f"<summary>{html.escape(_words(row))}</summary></entry>")
    return entries
