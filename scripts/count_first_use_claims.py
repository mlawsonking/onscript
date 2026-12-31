"""How many published Daily Lines, threads and phrase pages named an office as first for a phrase that is
also in our releases from before 2025? Reads committed files only.

  python scripts/count_first_use_claims.py            prints the counts, by party
  python scripts/count_first_use_claims.py --rows     also prints one row per line

Unit: one party's line on one day, or one party's posted thread. "Party" is the party whose line it is. The
party of the office named is counted beside it, because the line often names an office of the other party.
A thread counts when the day's phrase and "first recorded" with an office are both in the posted text."""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import config, earlier_use, util  # noqa: E402

# "first recorded in our corpus from Tom Cole (R-OK)", never the receipts post's "(first recorded ... 2025-01-02)".
NAMED = re.compile(r"first recorded (?:in our corpus )?from .{2,60}?\(([DRI])-[A-Z]{2}\)", re.IGNORECASE | re.DOTALL)
DATED = re.compile(r"\(first recorded (?:in our corpus )?\d{4}-\d\d-\d\d\)")


def main() -> int:
    phrase, lines, rows = {}, collections.defaultdict(collections.Counter), []
    for path in sorted((config.DERIVED / "days").glob("*.json")):
        day = util.read_json(path, {}) or {}
        for party, line in (day.get("daily_lines") or {}).items():
            text = ((line or {}).get("structured_output") or {}).get("composite") or (line or {}).get("composite") or ""
            top = (((line or {}).get("stats") or {}).get("top_phrase") or {}).get("text") or ""
            phrase[(path.stem, party)] = top
            lines[party]["lines"] += 1
            named = NAMED.search(text)
            if not named:
                continue
            found = earlier_use.lookup(top)
            lines[party]["named an office"] += 1
            lines[party]["named an office, earlier use " + found["state"]] += 1
            if found["state"] == earlier_use.HELD:
                lines[party]["office named was " + named.group(1)] += 1
            rows.append((path.stem, party, top, named.group(1), found["releases"], found["earliest"]))
    posts = collections.defaultdict(collections.Counter)
    for path in sorted((config.DERIVED / "manifest").glob("post-*.json")):
        record = util.read_json(path, {}) or {}
        for result in record.get("results") or []:
            if not (result.get("posted") is True and result.get("root_uri")):
                continue
            # Each post ends with a marker line; without it a name cut across two posts reads whole again.
            party = result.get("party")
            text = " ".join(re.sub(r"\n\U0001F916[^\n]*$", "", post) for post in result.get("thread") or [])
            posts[party]["threads"] += 1
            top = phrase.get((record.get("day"), party)) or ""
            state = earlier_use.lookup(top)["state"] if top in text else "phrase not in the thread"
            if NAMED.search(text):
                posts[party]["named an office"] += 1
                posts[party]["named an office, earlier use " + state] += 1
            if DATED.search(text):
                posts[party]["gave a first date"] += 1
    pages = collections.Counter()
    for path in sorted((config.DERIVED / "phrases").glob("*.json")):
        page = util.read_json(path, {}) or {}
        first = page.get("first_seen") or {}
        if (not page.get("ngram") or page.get("no_longer_tracked") or not first.get("bioguide") or first.get("tie")
                or not ("lane" in first or "corpus_start" in first) or (first.get("date") or "") < config.STAGE1_EPOCH):
            continue
        pages["named one first office"] += 1
        pages["named one first office, earlier use " + earlier_use.lookup(page["ngram"])["state"]] += 1
    print(json.dumps({"daily_lines": lines, "threads": posts, "phrase_pages": pages}, indent=1, sort_keys=True))
    if "--rows" in sys.argv:
        for row in rows:
            print(*row, sep=" | ")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
