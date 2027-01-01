"""Every number in corrections 25 to 30, except 25's and 29's recounts, which lines_and_feed_phrase_pages.py makes first.

  python scripts/corrections_2026_12/lines_and_feed_phrase_pages.py STATE_DIR WORK.json
  python scripts/corrections_2026_12/lines_and_feed_report.py STATE_DIR WORK.json docs/corrections-2026-12/lines-and-feed.json

"Printed" means read from git at BEFORE, the last site build under the old rules; "live" means the files in this checkout.
"""
import gzip
import html
import io
import json
import re
import statistics
import subprocess
import sys
import tarfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline import boilerplate, build, config, contracts, distill, document_families, eligibility, nomenclature, phrases, util  # noqa: E402
from pipeline.phrase_window import public_phrase_window  # noqa: E402

BEFORE = "e61710fae"          # data: assemble 2026-12-27, 11:59Z
AFTER = "3216e8048"           # data: assemble 2026-12-28, 01:29Z, the first job with PR 19, 21 and 22
HOLD_FROM = "2026-07-25"      # first day whose record could be made with the hold on capitalized runs (de0bfc095)
LAST_OLD_DAY = "2026-12-24"   # the last day record written by the old code (its manifest: 2026-12-26T01:28Z)
JOINED = ("joint:", "njoint:", "cosign:")

# Sentences the filter's pattern matches that do not say other messages were missing (read by hand).
# "The filter" is always the one on main at a7f55a321 (PR 19), copied here so that this record stays fixed.
DECEMBER_27_FILTER = re.compile(
    r"\b(?:no (?:other|single|further|additional|dominant|shared|one)\b|no (?:phrase|message)s?\b|nothing else\b"
    r"|not shared widely|we decline\b|not given further)", re.IGNORECASE)
NOT_ABSENCE = {("2026-07-17", "D"), ("2026-11-13", "D"), ("2026-11-20", "R")}
# Lines that do say it, in words the filter's pattern does not match (all 111 lines read by hand).
OTHER_WORDING = {("2026-07-20", "D"), ("2026-07-21", "D"), ("2026-07-24", "D"), ("2026-07-24", "R"),
                 ("2026-09-15", "R"), ("2026-09-25", "R"), ("2026-11-10", "D"), ("2026-12-01", "R"),
                 ("2026-12-03", "R"), ("2026-12-21", "R")}
# Every sentence, in any counted line, that makes the claim and that the December 27 filter leaves in place.
LEFT_BY_FILTER = {
    ("2026-07-20", "D"): ["do not converge on additional"], ("2026-07-21", "D"): ["the only line shared widely"],
    ("2026-07-24", "D"): ["do not converge further"], ("2026-07-24", "R"): ["do not report additional shared"],
    ("2026-08-06", "D"): ["do not have a common message"], ("2026-08-10", "R"): ["nothing further to report"],
    ("2026-08-12", "R"): ["do not have additional shared claims"], ("2026-08-20", "D"): ["nothing further to report"],
    ("2026-09-04", "D"): ["do not have shared language"], ("2026-09-10", "D"): ["do not have a dominant message"],
    ("2026-09-14", "D"): ["The closest to a common thread"], ("2026-10-13", "D"): ["The closest approach to a shared"],
    ("2026-10-21", "D"): ["The closest alignment is"],
    ("2026-09-15", "R"): ["does not show additional shared"],
    ("2026-09-25", "R"): ["only one phrase reached", "do not find a broader dominant"],
    ("2026-09-28", "D"): ["do not report additional shared phrasing"],
    ("2026-09-29", "D"): ["do not have a shared message"], ("2026-10-02", "D"): ["did not converge on a dominant"],
    ("2026-10-06", "D"): ["does not rise to a coordinated", "do not converge on a shared theme"], ("2026-10-09", "D"): ["do not have further messages"],
    ("2026-10-09", "R"): ["The only measured coordination", "not presenting a unified message"],
    ("2026-10-12", "D"): ["nothing further to state"], ("2026-10-20", "D"): ["nothing further to report"],
    ("2026-10-20", "R"): ["do not find a dominant message"], ("2026-10-29", "R"): ["The closest to a shared phrase", "do not find a dominant message"],
    ("2026-11-10", "D"): ["do not have additional shared messages"],
    ("2026-11-12", "D"): ["do not report a unified message"],
    ("2026-11-30", "D"): ["no claims, no nomenclature", "without a unifying line"],
    ("2026-12-01", "R"): ["the one message that rises"], ("2026-12-03", "R"): ["the extent of our shared message"],
    ("2026-12-21", "R"): ["do not find additional messages"]}
NO_PHRASE = "No phrase was shared by 3 or more of us today."


def matches(pattern, sentence):
    return bool(pattern.search(re.sub(r"[\"“][^\"”]*[\"”]", " ", sentence)))


def archive(commit, *paths):
    raw = subprocess.run(["git", "archive", commit, *paths], cwd=ROOT, capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        return {m.name: tar.extractfile(m).read().decode("utf-8") for m in tar if m.isfile()}


def table_rows(page):
    """{party: [(printed count, phrase)]} from a day page's two phrase columns."""
    out = {}
    for party, body in re.findall(r'<div class="pcol"><h3><span class="pill ([DR])">.*?<ol class="pcol-list">(.*?)</ol>',
                                  page, re.S):
        rows = []
        for li in re.findall(r"<li>(.*?)</li>", body, re.S):
            count = re.search(r'class="pcount">(\d+)<', li)
            if not count:
                continue
            rest = re.sub(r"<svg.*?</svg>", "", li, flags=re.S).split("</span>", 1)[1]
            rest = re.sub(r'<span class="faint">.*?</span>', "", rest, flags=re.S)
            rows.append((int(count.group(1)), " ".join(html.unescape(re.sub(r"<[^>]+>", "", rest)).split())))
        out[party] = rows
    return out


def text_of(line):
    return (line.get("structured_output") or {}).get("composite") or line.get("composite") or ""


def peak(series):
    return max((v for day in series.values() for v in day.values()), default=0)


def main(state, work, out):
    data = json.loads(Path(work).read_text(encoding="utf-8"))
    meta, counts, hits = data["meta"], data["counts"], data["hits"]
    days = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "data/derived/days").glob("*.json"))}
    old_days = [d for d in days if d <= LAST_OLD_DAY]
    capital_only = {(sid, g) for sid, grams in data["capital_only"].items() for g in grams}
    cuts = reading_times(days, meta)
    before = archive(BEFORE, "data/derived/phrases", "site/public/day")
    tables = {d: table_rows(before.get(f"site/public/day/{d}.html", "")) for d in days}
    report = {"measured_on": "2026-12-30", "store": "data-latest state archive: statements.jsonl.gz", "statements": len(meta),
              "statements_through": max(m["day"] for m in meta.values()), "before_commit": BEFORE, "after_commit": AFTER,
              "readings_made_before_their_manifest": {d: t for d, t in cuts.items() if t != manifest_time(d)},
              "command": "see the docstrings of lines_and_feed_phrase_pages.py and lines_and_feed_report.py"}

    # ---- 25 and 29: phrase pages -------------------------------------------------------------
    printed, live = {}, {}
    for name, text in before.items():
        if name.startswith("data/derived/phrases/") and not name.endswith("/top.json"):
            page = json.loads(text)
            printed[page["ngram"]] = page
    for path in (ROOT / "data/derived/phrases").glob("*.json"):
        if path.stem != "top":
            page = json.loads(path.read_text(encoding="utf-8"))
            live[page["ngram"]] = page

    def recount(gram, rule):
        return {day: {p: rows.get(p, {}).get(rule, 0) for p in "DR"}
                for day, rows in counts.get(gram, {}).items() if day >= config.STAGE1_EPOCH}

    def series(page):
        return {r["day"]: {p: int(r.get(p) or 0) for p in "DR"} for r in public_phrase_window(page)["series"]}

    def moved(a, b):
        return any((a.get(d) or {"D": 0, "R": 0}) != (b.get(d) or {"D": 0, "R": 0}) for d in set(a) | set(b))

    rows = []
    for gram, page in sorted(printed.items()):
        old, now = series(page), series(live[gram])
        caps, letters, plain = (recount(gram, k) for k in ("caps_then", "now_then", "plain_then"))
        lift = [(d, p) for d in caps for p in "DR" if caps[d][p] > plain[d][p] and caps[d][p] > (old.get(d) or {p: 0})[p]]
        rows.append({"phrase": gram, "slug": page["slug"], "printed": peak(old), "all_uses": peak(caps),
                     "all_uses_letters_joined": peak(letters), "today_recount": peak(recount(gram, "now")),
                     "live": peak(now), "no_longer_tracked": bool(live[gram].get("no_longer_tracked")),
                     "printed_first": page["first_seen"]["date"], "live_first": live[gram]["first_seen"]["date"],
                     "day_raised_by_capitals": bool(lift), "first_plain": min((d for d, v in plain.items() if any(v.values())), default="9"),
                     "first_all": min((d for d, v in caps.items() if any(v.values())), default="9"),
                     "either_apostrophe": either_peak(data["counts"], gram),
                     "peak_party": peak_party(caps), "day_moved_caps": moved({d: v for d, v in old.items() if any(v.values())},
                                             {d: v for d, v in caps.items() if any(v.values())})})
    # A page no longer tracked whose recount is not pushed under three by letters had left the ledger before this job;
    # its number was already frozen, so it says nothing about either change.
    for r in rows:
        r["frozen_before"] = r["no_longer_tracked"] and not r["all_uses_letters_joined"] < 3 <= r["all_uses"]
    frozen = sum(r["frozen_before"] for r in rows)
    every, rows = rows, [r for r in rows if not r["frozen_before"]]
    tracked = [r for r in rows if not r["no_longer_tracked"]]
    up = [r for r in rows if r["all_uses"] > r["printed"]]
    gain = [r["all_uses"] - r["printed"] for r in up]
    report["capitalized"] = {
        "unit": "independent sources, busiest party-day, D and R", "denominator": "phrase pages at BEFORE",
        "pages": len(every), "frozen_before": frozen, "pages_counted": len(rows), "pages_live_now": len(live),
        "caps_only": {"peak_rises": len(up), "median_rise": statistics.median(gain) if gain else 0, "max_rise": max(gain, default=0),
                      "peak_falls": sum(r["all_uses"] < r["printed"] for r in rows),
                      "some_day_raised_by_capitals": sum(r["day_raised_by_capitals"] for r in rows),
                      "some_day_raised_and_still_updated": sum(r["day_raised_by_capitals"] for r in tracked),
                      "first_day_earlier_with_capitals": sum(r["first_all"] < r["first_plain"] for r in rows),
                      "some_day_moves_for_any_reason": sum(r["day_moved_caps"] for r in rows),
                      "note": "old = printed pages; new = every use, letters not joined, releases collected by the last old job"},
        "tracked_pages": len(tracked), "no_longer_tracked_of_all_pages": sum(r["no_longer_tracked"] for r in every),
        "live_vs_printed": {"peak_higher": sum(r["live"] > r["printed"] for r in rows),
                            "peak_lower": sum(r["live"] < r["printed"] for r in rows),
                            "first_date_earlier": sum((r["live_first"] or "9") < (r["printed_first"] or "9") for r in rows)},
        "letters_after_caps": {"peak_falls": sum(r["all_uses_letters_joined"] < r["all_uses"] for r in rows),
                               "peak_rises": sum(r["all_uses_letters_joined"] > r["all_uses"] for r in rows),
                               "rises": [{k: r[k] for k in ("phrase", "slug", "all_uses", "all_uses_letters_joined")} for r in rows
                                         if r["all_uses_letters_joined"] > r["all_uses"]],
                               "falls_below_3": sum(r["all_uses_letters_joined"] < 3 <= r["all_uses"] for r in rows)},
        "apostrophes": {"tracked_pages_with_higher_peak_if_read_as_one": sum(r["either_apostrophe"] > r["live"] for r in tracked),
                        "pages": [{k: r[k] for k in ("phrase", "slug", "live", "either_apostrophe")}
                                  for r in sorted(tracked, key=lambda r: r["live"] - r["either_apostrophe"])
                                  if r["either_apostrophe"] > r["live"]]},
        "live_equals_recount": sum(r["live"] == r["today_recount"] for r in tracked),
        "live_minus_recount": dict(sorted(Counter(r["live"] - r["today_recount"] for r in tracked).items())),
        "examples": [r for r in sorted(rows, key=lambda r: r["printed"] - r["live"])
                     if r["phrase"] in ("the farm bill", "the epstein files", "and national security",
                                        "the trump administration's", "the working families", "the 119th congress")],
        "largest_live_rises": sorted(tracked, key=lambda r: r["printed"] - r["live"])[:12],
        "largest_caps_rises": sorted(rows, key=lambda r: r["printed"] - r["all_uses"])[:12],
        "live_no_longer_tracked_all_pages": sum(bool(p.get("no_longer_tracked")) for p in live.values()),
    }
    # The real privacy list was present when the public ledger was built, so its own split is the check.
    ledger = json.loads((Path(state) / "ledger.json").read_text(encoding="utf-8"))
    held = first_held = peak_held = ledger_ok = ledger_n = 0
    for gram, page in live.items():
        entry = ledger.get(gram)
        if not entry:
            continue
        ledger_n += 1
        ledger_ok += phrases_series(entry) == {d: v for d, v in series(page).items() if any(v.values())}
        cells = [(d, p, row.get(p, 0), phrases.shown_count(row, p)) for d, row in entry["daily"].items() for p in "DR"]
        held += any(a != b for _d, _p, a, b in cells)
        peak_held += max(a for _d, _p, a, _b in cells) > max(b for _d, _p, _a, b in cells)
        first_held += min(d for d, _p, a, _b in cells if a) < min((d for d, _p, _a, b in cells if b), default="9")
    report["capitalized"]["ledger_split_under_todays_rules"] = {
        "pages_in_ledger": ledger_n, "live_series_equals_ledger": ledger_ok, "some_day_has_capitalized_only_sources": held,
        "peak_depends_on_them": peak_held, "first_day_depends_on_them": first_held}

    # Day tables: each printed row against the releases held when that day's reading was made, in the unit the row
    # printed (sources until late December, then offices). Late arrivals and shared letters cannot enter. A row counts
    # when the printed number is below all uses AND some sources had only uses inside a run of capitalized words.
    seen_rows, kinds, lowered = 0, Counter(), []
    pools = hits_index(hits, meta, data["either"])
    for d in old_days:
        for party, prows in tables[d].items():
            for shown, gram in prows:
                if d < HOLD_FROM or gram not in counts:
                    continue
                seen_rows += 1
                stored = next((r for r in table_source(days[d], party) if r["ngram"] == gram), {})
                key = 1 if stored.get("office_counts") else 2
                pool = [row for row in pools.get((gram, d, party), ()) if row[key] and row[0] <= cuts[d]]
                every_use = len({row[key] for row in pool})
                plain = len({row[key] for row in pool if (row[3], gram) not in capital_only})
                kinds["equals all uses" if shown == every_use else "above all uses" if shown > every_use
                      else "below, no capitalized-only source" if plain == every_use
                      else "below, equals the count without capitalized-only sources" if shown == plain
                      else "below, capitalized uses explain part"] += 1
                if shown < every_use and plain < every_use:
                    lowered.append({"day": d, "party": party, "phrase": gram, "printed": shown,
                                    "without_capitalized_only": plain, "all_uses": every_use})
    report["capitalized"]["day_tables"] = {
        "unit": "the unit each row printed, releases held when the reading was made", "from_day": HOLD_FROM,
        "rows_recounted": seen_rows, "outcomes": dict(kinds), "rows_printed_lower": len(lowered),
        "days": sorted({r["day"] for r in lowered}), "low_rows": lowered}

    # ---- 26: nothing else was shared -----------------------------------------------------------
    lines = [(d, p, text_of(l)) for d in old_days for p in "DR"
             if (l := (days[d].get("daily_lines") or {}).get(p)) and l.get("generator") == "sonnet_direct"]
    listed = []
    for d, p, text in lines:
        parts = contracts.sentence_parts(text)
        hit = any(matches(DECEMBER_27_FILTER, part) for part in parts)
        if (hit and (d, p) not in NOT_ABSENCE) or (d, p) in OTHER_WORDING:
            flat = fold(text)
            others = [(n, g) for n, g in tables[d].get(p, []) if fold(g) not in flat]
            listed.append({"day": d, "party": p, "filter_catches": hit, "table_rows": len(tables[d].get(p, [])),
                           "rows_not_named_in_line": len(others),
                           "largest_not_named": max(others, default=(0, ""))})
    assert set(LEFT_BY_FILTER) <= {(r["day"], r["party"]) for r in listed}
    still = []
    for (d, p), text in ((k, dict(((d, p), t) for d, p, t in lines)[k]) for k in LEFT_BY_FILTER):
        for piece in LEFT_BY_FILTER[(d, p)]:
            found = [part for part in contracts.sentence_parts(text) if piece in part]
            assert found and not any(matches(DECEMBER_27_FILTER, part) for part in found), (d, p, piece)
            still += [{"day": d, "party": p, "words": piece} for part in found if not matches(distill._ABSENCE, part)]
    live_pages = {d: fold(html.unescape(re.sub(r"<[^>]+>", " ", (ROOT / f"site/public/day/{d}.html").read_text(
        encoding="utf-8")))) for d in days if (ROOT / f"site/public/day/{d}.html").exists()}
    after_lines = [(d, p) for d in days if d > LAST_OLD_DAY for p in "DR"
                   if ((days[d].get("daily_lines") or {}).get(p) or {}).get("generator") == "sonnet_direct"]
    report["nothing_else"] = {
        "model_lines_through": LAST_OLD_DAY, "model_lines": len(lines),
        "december_27_filter_matches": sum(any(matches(DECEMBER_27_FILTER, x) for x in contracts.sentence_parts(t))
                                          for _d, _p, t in lines),
        "lines_december_27_filter_leaves_claim_in": len(LEFT_BY_FILTER),
        "of_these_it_removes_nothing_from": len(OTHER_WORDING),
        "filter_in_this_checkout_still_leaves": still,
        "lines_filter_in_this_checkout_still_leaves": len({(x["day"], x["party"]) for x in still}),
        "lines_filter_in_this_checkout_sends_to_template": [(d, p) for d, p, t in lines if not distill.drop_absence_sentences(t)],
        "matches_that_are_not_such_claims": len(NOT_ABSENCE),
        "lines_with_claim": len(listed), "december_27_filter_removes_something": sum(r["filter_catches"] for r in listed),
        "by_party": dict(Counter(r["party"] for r in listed)),
        "unnamed_phrase_printed_at_5_or_more": sum(r["largest_not_named"][0] >= 5 for r in listed),
        "above_a_table_with_rows": sum(r["table_rows"] > 0 for r in listed),
        "table_lists_phrase_line_does_not_name": sum(r["rows_not_named_in_line"] > 0 for r in listed),
        "days": sorted({r["day"] for r in listed}), "days_with_page": sorted({r["day"] for r in listed} & set(live_pages)),
        "model_lines_since_fix": after_lines, "lines": listed}

    # ---- 27: most synchronized phrase ------------------------------------------------------------
    index = hits_index(hits, meta)
    by_day = defaultdict(list)
    with gzip.open(Path(state) / "statements.jsonl.gz", "rt", encoding="utf-8") as f:
        for row in f:
            s = json.loads(row)
            if s["published_at"] in days and s.get("lane") == 1:
                by_day[s["published_at"]].append(s)
    named, wrong, reworded, unnamed = 0, [], [], []
    for d in old_days:
        cut = cuts[d]
        for p in "DR":
            line = (days[d].get("daily_lines") or {}).get(p)
            stored = {r["ngram"]: r for r in table_source(days[d], p)}
            if not line or not tables[d].get(p):
                continue
            own = []
            for shown, gram in tables[d][p]:
                row = dict(stored.get(gram) or {"ngram": gram})
                row["office_counts"] = {q: held_offices(index, gram, d, q, cut) for q in "DR"}
                own.append(row)
            build.attach_day_names(own, [s for s in by_day[d] if (s.get("observed_at") or "") <= cut], d)
            best = most_offices(own, p, d)
            top = ((line.get("stats") or {}).get("top_phrase") or {}).get("text")
            if text_of(line).startswith("Composite withheld"):
                continue
            if top and fold(top) in fold(text_of(line)):
                said = "synchronized" in text_of(line)      # the usual wording; the rest name the phrase another way
                named += said
                mine = held_offices(index, top, d, p, cut)
                printed_n = ((line.get("stats") or {}).get("top_phrase") or {}).get("members")
                if best and best["offices"] > max(mine, 0 if mine else printed_n or 0) and fold(best["ngram"]) != fold(top):
                    (wrong if said else reworded).append({"day": d, "party": p, "named": top, "printed": printed_n, "named_offices": mine,
                                  "larger": best["ngram"], "larger_offices": best["offices"],
                                  "larger_printed_in_table": next(n for n, g in tables[d][p] if g == best["ngram"])})
            elif best and not top:
                unnamed.append({"day": d, "party": p, "larger": best["ngram"], "larger_offices": best["offices"]})
    since = []
    for d in days:
        for p in "DR" if d > LAST_OLD_DAY else ():
            line, own = (days[d].get("daily_lines") or {}).get(p) or {}, (days[d].get("sync_by_party") or {}).get(p) or []
            top = ((line.get("stats") or {}).get("top_phrase") or {})
            best = most_offices(own, p, d)
            since.append({"day": d, "party": p, "named": top.get("text"), "printed": top.get("members"),
                          "rule_picks": best and best["ngram"], "offices": best and best["offices"]})
    quoted = [(d, p) for d in old_days for p in "DR" if NO_PHRASE in text_of((days[d].get("daily_lines") or {}).get(p) or {})]
    false = [k for k in quoted if any(n >= 3 for n, _g in tables[k[0]].get(k[1], []))]
    assert set(false) <= {(r["day"], r["party"]) for r in unnamed}
    report["which_phrase"] = {"since_fix": since,
        "no_phrase_sentence": {"text": NO_PHRASE, "lines": len(quoted), "false_above_own_table": len(false),
                               "false_by_party": dict(Counter(p for _d, p in false)),
                               "false_days": [d for d, _p in false], "table_empty": len(quoted) - len(false)},
        "unit": "distinct offices, releases collected by the day's publication time", "days_with_record": len(old_days),
        "lines_saying_synchronized_above_a_table": named, "another_listed_phrase_in_more_offices": len(wrong),
        "by_party": dict(Counter(r["party"] for r in wrong)), "no_phrase_named_though_listed": len(unnamed),
        "unnamed_by_party": dict(Counter(r["party"] for r in unnamed)),
        "worded_another_way": reworded,
        "days_wrong": sorted({r["day"] for r in wrong + reworded}), "wrong": wrong, "unnamed": unnamed}

    # ---- 28: feed counts, as each feed entry last stood before the change ---------------------------
    commits = subprocess.run(["git", "log", "--format=%h", BEFORE, "--", "site/public/feed.xml"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.split()
    feed = {}
    for commit in commits:                       # newest first: the first sighting of a day is its last old entry
        text = subprocess.run(["git", "show", f"{commit}:site/public/feed.xml"], cwd=ROOT, capture_output=True,
                              check=True).stdout.decode("utf-8")
        for d, dem, rep in re.findall(r"/day/(\d{4}-\d\d-\d\d)\.html</id>.*?<summary>Democrats: (\d+) synchronized phrases?; "
                                      r"Republicans: (\d+) synchronized", text):
            feed.setdefault(d, (int(dem), int(rep)))
    compared = {d: (v, (len(tables[d].get("D", [])), len(tables[d].get("R", [])))) for d, v in sorted(feed.items()) if d in tables}
    with_table = {d: v for d, v in compared.items() if any(v[1])}
    off = {d: {"feed": v[0], "page": v[1]} for d, v in with_table.items() if v[0] != v[1]}
    live_feed = (ROOT / "site/public/feed.xml").read_text(encoding="utf-8")
    live_entries = re.findall(r"/day/(\d{4}-\d\d-\d\d)\.html</id>.*?Democrats (\d+), Republicans (\d+)\.", live_feed)
    live_ok = 0
    for d, dem, rep in live_entries:
        t = table_rows((ROOT / f"site/public/day/{d}.html").read_text(encoding="utf-8"))
        live_ok += (int(dem), int(rep)) == (len(t.get("D", [])), len(t.get("R", [])))
    report["feed"] = {
        "feed_versions_read": len(commits), "days_in_feed": len(compared), "days_with_table": len(with_table),
        "days_wrong": len(off), "feed_over_ten": sum(max(v["feed"]) > 10 for v in off.values()),
        "party_too_low": dict(Counter(p for v in off.values() for i, p in enumerate("DR") if v["feed"][i] < v["page"][i])),
        "party_too_high": dict(Counter(p for v in off.values() for i, p in enumerate("DR") if v["feed"][i] > v["page"][i])),
        "live_entries": len(live_entries), "live_entries_matching_page": live_ok, "wrong": off}

    # ---- 29: shared letters ---------------------------------------------------------------------------
    def unit(m, key):
        return m[key] or m["bio"]

    letters = {}
    for label, start in (("whole_store", "2025-01-01"), ("since_2026_06_25", "2026-06-25")):
        pool = [m for m in meta.values() if m["lane_party"] and m["bio"] and m["day"] >= start]
        was = {(m["day"], m["lane_party"], unit(m, "before")) for m in pool}
        now = {(m["day"], m["lane_party"], unit(m, "now")) for m in pool}
        letters[label] = {"releases": len(pool), "releases_changing_source": sum(m["before"] != m["now"] for m in pool),
                          "day_party_sources_before": len(was), "day_party_sources_now": len(now)}
    claims = []
    for d in old_days:
        for p, tps in (days[d].get("talking_points") or {}).items():
            for tp in tps or []:
                ms = [meta[s] for s in tp.get("statements") or [] if s in meta]
                claims.append({"day": d, "party": p, "label": tp["label"], "missing": len(tp.get("statements") or []) - len(ms),
                               "printed_members": tp.get("member_count"),
                               "sources_before": len({unit(m, "before") for m in ms}),
                               "sources_now": len({unit(m, "now") for m in ms})})
    texts = {s["id"]: s for rows_ in by_day.values() for s in rows_}
    cutoffs = {}
    for share in (0.4, 0.6, 0.8):
        config.SHARED_LETTER_SHARE_MIN, was = share, config.SHARED_LETTER_SHARE_MIN
        n = Counter()
        for d in old_days:
            for p, tps in (days[d].get("talking_points") or {}).items():
                for tp in tps or []:
                    ids = [i for i in tp.get("statements") or [] if i in texts]
                    own = [{**texts[i], "joint_group": meta[i]["before"], "document_family": None} for i in ids]
                    first = len({r["joint_group"] or r["member"]["bioguide"] for r in own})
                    document_families._apply_shared_letters(own)
                    n["newly under 3 " + p] += len({r["joint_group"] or r["member"]["bioguide"] for r in own}) < 3 <= first
        config.SHARED_LETTER_SHARE_MIN = was
        cutoffs[str(share)] = {**n, "total": sum(n.values())}
    fell = [r for r in rows if r["all_uses_letters_joined"] < 3 <= r["all_uses"]]
    short = [c for c in claims if c["sources_now"] < 3]
    aug = [c for c in claims if c["day"] == "2026-08-18"]
    report["shared_letters"] = {
        "cutoff": config.SHARED_LETTER_SHARE_MIN, "run": config.SHARED_LETTER_SHINGLE_K, **letters,
        "groups_with_letters_since_2026_06_25": len({m["now"] for m in meta.values()
                                                     if m["before"] != m["now"] and m["day"] >= "2026-06-25"}),
        "claims_newly_under_3_by_cutoff": {"measured": "copies joined only among the claim's own releases", **cutoffs},
        "pages_falling_below_3_by_party_of_old_peak": dict(Counter(r["peak_party"] for r in fell)),
        "pages_counted_by_party_of_old_peak": dict(Counter(r["peak_party"] for r in rows)),
        "claims": len(claims), "days_newly_under_3": sorted({c["day"] for c in short if c["sources_before"] >= 3}),
        "claims_with_a_release_not_in_store": sum(c["missing"] > 0 for c in claims),
        "under_3_now": len(short), "under_3_before": sum(c["sources_before"] < 3 for c in claims),
        "newly_under_3": dict(Counter(c["party"] for c in short if c["sources_before"] >= 3)),
        "short_claims": short, "claims_2026_08_18": aug}

    # ---- 30: complete the next morning ------------------------------------------------------------------
    have = Counter((m["day"], m["party"]) for m in meta.values())
    grew = []
    for d in days:
        if d < "2026-07-10" or d > LAST_OLD_DAY:
            continue
        for p in "DR":
            line = (days[d].get("daily_lines") or {}).get(p)
            then = ((line or {}).get("stats") or {}).get("statements")
            if then is not None:
                grew.append({"day": d, "party": p, "published_on": then, "held_now": have[(d, p)]})
    report["completeness"] = {
        "unit": "press releases by party and day; now = store collected through 2026-12-30", "party_days": len(grew),
        "published_on": sum(r["published_on"] for r in grew), "held_now": sum(r["held_now"] for r in grew),
        "through_2026_12_10": [f(r) for f in [lambda k: sum(r[k] for r in grew if r["day"] <= "2026-12-10")] for r in ("published_on", "held_now")],
        "grew": sum(r["held_now"] > r["published_on"] for r in grew), "shrank": sum(r["held_now"] < r["published_on"] for r in grew),
        "published_under_half": sum(r["published_on"] < r["held_now"] / 2 for r in grew),
        "by_party": {p: [sum(r[k] for r in grew if r["party"] == p) for k in ("published_on", "held_now")] for p in "DR"},
        "dec_10": [r for r in grew if r["day"] == "2026-12-10"],
        "hours_from_day_end_to_publication": lag([d for d in old_days if d >= "2026-07-10"]), "party_day_rows": grew,
        "reading_made": made([d for d in days if d >= "2026-07-10"])}
    Path(out).write_text(json.dumps(report, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    skip = {"lines", "wrong", "unnamed", "largest_live_rises", "largest_caps_rises", "short_claims", "party_day_rows", "days", "days_with_page", "days_wrong"}
    for key, val in report.items():
        print(key, json.dumps({k: v for k, v in val.items() if k not in skip or not isinstance(v, (list, dict))}
                              if isinstance(val, dict) else val, ensure_ascii=False)[:3500])


def may_be_message(gram, day, families):
    """eligibility.classify_phrase == "message", without its first test. That test is the privacy gate, which needs
    the salt; every phrase asked about here is already in a published table, so it has passed the gate."""
    if nomenclature.is_nomenclature(gram, util.congress_for_date(day)) or eligibility._names_only_a_congress(gram):
        return False
    if any(rule.search(gram) for rule in (eligibility._TITLE_REFERENCE, eligibility._PROCEDURAL, eligibility._BIOGRAPHICAL)):
        return False
    return (not boilerplate.is_scaffold_key(gram) and boilerplate.content_word_count(gram) >= boilerplate.MIN_CONTENT_WORDS
            and (families is None or families >= 3))


def most_offices(rows, party, day):
    """build.most_synchronized with may_be_message in place of the gated classifier: the party's own listed
    phrase, not a name that day, that the most offices used. Ties keep table order."""
    best = None
    for row in rows:
        offices = row["office_counts"][party]
        if offices < config.SYNC_MIN_MEMBERS or (best and offices <= best["offices"]) or build._a_name_that_day(row):
            continue
        if may_be_message(row["ngram"], day, (row.get("family_counts") or {}).get(party)):
            best = {**row, "offices": offices}
    return best


def phrases_series(entry):
    """The ledger's counts in the shape of a page's window: D and R, days with any use, since the epoch."""
    return {d: v for d, row in entry["daily"].items() if d >= config.STAGE1_EPOCH
            for v in [{p: row.get(p, 0) for p in "DR"}] if any(v.values())}


def fold(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower().replace("’", "'").replace("'", "")).split())


def manifest_time(day):
    path = ROOT / f"data/derived/manifest/assemble-{day}.json"
    return (json.loads(path.read_text(encoding="utf-8")).get("generated_at") if path.exists() else None) or "9999"


def reading_times(days, meta):
    """{day: the collection time its published reading rests on}. Some manifests are from a second run that kept the
    first run's line and table (2026-12-10: 71 releases printed, 162 held at the manifest's time), so take the time
    whose holdings come closest to the release counts the page printed. The manifest's own time wins a tie."""
    seen = defaultdict(lambda: defaultdict(list))
    for m in meta.values():
        if m["lane_party"] and m["seen"]:
            seen[m["day"]][m["lane_party"]].append(m["seen"])
    out = {}
    for d, record in days.items():
        printed = {p: ((record.get("daily_lines") or {}).get(p) or {}).get("stats", {}).get("statements") for p in "DR"}
        printed = {p: n for p, n in printed.items() if n is not None}
        times = [manifest_time(d)] + sorted({t for p in "DR" for t in seen[d][p] if t < manifest_time(d)}, reverse=True)
        out[d] = min(times, key=lambda t: sum(abs(n - sum(x <= t for x in seen[d][p])) for p, n in printed.items()))
    return out


def either_peak(counts, gram):
    """The page's peak under today's rules if ' and ’ were one character. Phrases without one are unchanged."""
    rows = counts.get(boilerplate.fold_token(gram), {})
    return max((rows[d].get(p, {}).get("either", 0) for d in rows for p in "DR" if d >= config.STAGE1_EPOCH), default=0)


def peak_party(series_):
    best = {p: max((v[p] for v in series_.values()), default=0) for p in "DR"}
    return "tie" if best["D"] == best["R"] else max(best, key=best.get)


_INDEX = {}


def hits_index(hits, meta, either=None):
    if not _INDEX:
        for sid, grams in hits.items():
            m = meta[sid]
            for g in grams:
                _INDEX.setdefault((g, m["day"], m["lane_party"]), []).append((m["seen"] or "", m["bio"], m["before"] or m["bio"] or sid, sid))
        for sid, grams in (either or {}).items():            # both apostrophes read as one, as the lines now count
            m = meta[sid]
            for g in grams:
                _INDEX.setdefault(("either " + g, m["day"], m["lane_party"]), []).append((m["seen"] or "", m["bio"]))
    return _INDEX


def held_offices(index, gram, day, party, cut):
    folded = boilerplate.fold_token(gram)
    gram = "either " + folded if "'" in folded else gram
    return len({bio for seen, bio, *_rest in index.get((gram, day, party), ()) if bio and seen <= cut})


def table_source(day, party):
    return ((day.get("sync_by_party") or {}).get(party) or []) + [r for r in day.get("top_synchronized") or []]


def made(days):
    """When each day's record was made, Washington time, from its run manifest."""
    from datetime import date, datetime, timedelta
    from zoneinfo import ZoneInfo
    out = Counter()
    for d in days:
        t = datetime.fromisoformat(manifest_time(d).replace("Z", "+00:00")) if manifest_time(d) != "9999" else None
        if t:
            t, following = t.astimezone(ZoneInfo("America/New_York")), date.fromisoformat(d) + timedelta(days=1)
            out["next morning" if t.date() == following and t.hour < 12 else "after noon the next day or later"] += 1
    return dict(out)


def lag(days):
    from datetime import datetime
    out = []
    for d in days:
        t = manifest_time(d)
        if t != "9999":
            out.append((datetime.fromisoformat(t.replace("Z", "+00:00")).replace(tzinfo=None)
                        - datetime.fromisoformat(d)).total_seconds() / 3600 - 24)
    return {"n": len(out), "median": round(statistics.median(out), 1), "min": round(min(out), 1), "max": round(max(out), 1)}


if __name__ == "__main__":
    main(*sys.argv[1:4])
