"""Recount every published "N of us" claim and "most synchronized phrase" number (corrections 18 to 21).

usage: python scripts/corrections_2026_12/claim_counts.py STATE_DIR OUT_JSON
  STATE_DIR  folder with statements.jsonl.gz and extractions.jsonl, from the public data-latest state archive
  OUT_JSON   full machine output

Estimator  offices = distinct bioguides whose lane 1, non-syndicated release of that party and day carries
           the phrase anywhere in its full text (boilerplate tokenizer, apostrophes folded).
Unit       offices. Units (a joint release counts once) and releases are carried beside it.
Window     each day record up to LAST_DAY, the last one built before the fix. It is read from the records:
           the first record whose phrase rows carry an `offices` field is the first one built after it.
Two bases  "then": releases whose observed_at is at or before the day's assemble manifest generated_at.
           "now":  every release for the day in STATE_DIR.
           observed_at is the source feed's clock, so on a few party-days the feed held releases our own copy
           did not have yet. A party-day is `rebuilt` only when the "then" releases match the number the
           record printed to within 1 release or 5%; "then" is used as evidence only on those.
Missed     on rebuilt party-days, a counted release that has no stored excerpt with the phrase, and whether it
           sits at the extractor's limit of excerpts per release (STATE_DIR/extractions.jsonl).
Privacy    no salt is used, so held names are not applied to the counts. A claim's text is written out only
           when the rendered day page shows it today; otherwise it is counted and its text left out.
"""
import collections
import glob
import gzip
import html
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from pipeline import boilerplate, site  # noqa: E402

STATE, OUT = sys.argv[1], sys.argv[2]
sys.stdout.reconfigure(encoding="utf-8")


def read(path):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}


def fold(text):
    return " ".join(boilerplate.fold_token(t) for t in re.findall(r"[^\s]+", (text or "").lower()))


EXCERPTS = 5  # the most excerpts pipeline/extract.py keeps from one release
records = {os.path.basename(p)[:-5]: read(p) for p in sorted(glob.glob(f"{REPO}/data/derived/days/*.json"))}
fixed = [d for d, r in records.items() if any("offices" in row for row in r.get("top_synchronized") or [])]
FIRST_FIXED = min(fixed)
LAST_DAY = max(d for d in records if d < FIRST_FIXED)

pool = collections.defaultdict(list)
newest = ""
with gzip.open(f"{STATE}/statements.jsonl.gz", "rt", encoding="utf-8") as fh:
    for line in fh:
        s = json.loads(line)
        newest = max(newest, s.get("observed_at") or "")
        if s.get("lane") != 1 or s["published_at"] not in records:
            continue
        m = s.get("member") or {}
        pool[(s["published_at"], m.get("party"))].append({
            "id": s["id"], "observed": s.get("observed_at") or "", "office": m.get("bioguide"), "syndicated": bool(s.get("syndicated")),
            "unit": s.get("joint_group") or m.get("bioguide") or s["id"], "text": s.get("text") or "", "folded": None})


fragments = {}
for line in open(f"{STATE}/extractions.jsonl", encoding="utf-8"):
    row = json.loads(line)
    fragments[row["id"]] = [f["text"] for f in row.get("fragments") or [] if f.get("text")]


def carriers(day, party, phrase):
    want = [boilerplate.fold_token(t) for toks in boilerplate.sentences(phrase) for t in toks]
    if not want:
        return []
    needle = " " + " ".join(want) + " "
    out = []
    for s in pool[(day, party)]:
        if s["syndicated"] or not s["office"]:
            continue
        if s["folded"] is None:
            s["folded"] = [" " + " ".join(boilerplate.fold_token(t) for t in toks) + " "
                           for toks in boilerplate.sentences(s["text"])]
        if any(needle in sent for sent in s["folded"]):
            out.append(s)
    return out


def curly(text, phrase):
    return any(" " + phrase.lower() + " " in " " + " ".join(toks) + " " for toks in boilerplate.sentences(text))


def missed(day, party, phrase, cut):
    rows = [s for s in carriers(day, party, phrase) if s["observed"] <= cut]
    out = [s for s in rows if not any(boilerplate.contains_gram(f, phrase) for f in fragments.get(s["id"], []))]
    return {"releases": len(out), "at_excerpt_limit": sum(len(fragments.get(s["id"], [])) >= EXCERPTS for s in out)}


def tally(day, party, phrase, cut):
    rows = carriers(day, party, phrase)
    then = [s for s in rows if s["observed"] <= cut]
    return {name: {"offices": len({s["office"] for s in part}), "units": len({s["unit"] for s in part}),
                   "releases": len(part),
                   "straight_apostrophe_only": len({s["office"] for s in part} - {
                       s["office"] for s in part if "\u2019" not in phrase or curly(s["text"], phrase)})} for name, part in (("then", then), ("now", rows))}


def page_text(day):
    path = REPO / "site/public/day" / f"{day}.html"
    if not path.exists():
        return None
    body = path.read_text(encoding="utf-8")
    return fold(html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"(?s)<(style|script).*?</\1>", " ", body))))


claims, tops, pools, binding = [], [], [], []
for day, rec in records.items():
    cut = read(f"{REPO}/data/derived/manifest/assemble-{day}.json").get("generated_at") or "9999"
    page = page_text(day)
    for party, dl in (rec.get("daily_lines") or {}).items():
        dl = dl or {}
        line = (dl.get("structured_output") or {}).get("composite") or dl.get("composite") or ""
        lf = fold(line)
        stats = dl.get("stats") or {}
        held = pool[(day, party)]
        n_then, n_print = sum(1 for s in held if s["observed"] <= cut), stats.get("statements")
        rebuilt = n_print is not None and abs(n_then - n_print) <= max(1, 0.05 * n_print)
        pools.append({"day": day, "party": party, "printed_releases": n_print, "then": n_then, "now": len(held),
                      "rebuilt": rebuilt, "exact": n_then == n_print})
        stat_tps = [t for t in stats.get("talking_points") or [] if isinstance(t, dict)]
        by_claim = {t.get("claim_id"): t for t in stat_tps if t.get("claim_id")}
        for i, tp in enumerate((rec.get("talking_points") or {}).get(party) or []):
            label, n = tp.get("label") or "", tp.get("member_count")
            st = by_claim.get(tp.get("claim_id")) or next((t for t in stat_tps if t.get("label") == label), {})
            quotes = [q for q in (tp.get("display_quote"), st.get("quote"), label) if q]
            in_line = next((q for q in quotes if fold(q) in lf and re.search(rf"\b{n}\b", line)), None)
            shown = bool(page) and any(fold(q) in page for q in quotes)
            row = {"day": day, "party": party, "printed": n, "in_line": in_line is not None, "on_page_today": shown, "rebuilt": rebuilt,
                   "missed": missed(day, party, label, cut),
                   **tally(day, party, label, cut),
                   "stored_offices": (tp.get("counts") or {}).get("offices"),
                   "stored_links": sum(1 for c in tp.get("citations") or [] if (c or {}).get("url")),
                   "stored_link_offices": len({c.get("office_id") or c.get("member")
                                               for c in tp.get("citations") or [] if (c or {}).get("url")})}
            row["phrase"] = label if shown else None
            row["note_on_page"] = site.claim_shortfall(tp)
            if in_line and fold(in_line) != fold(label):
                row["line_quote"] = in_line if fold(in_line) in (page or "") else None
                row["line_quote_counts"] = tally(day, party, in_line, cut)
            claims.append(row)
            if day in ("2026-06-30", "2026-07-14"):
                stat_i = stat_tps[i] if i < len(stat_tps) else None
                binding.append({"day": day, "party": party, "index": i, "printed": n, "phrase": row["phrase"],
                                "in_line": row["in_line"], "links": row["stored_links"],
                                "binding_note_fires": bool(site._stored_claim_binding_fails(tp, stat_i, day))})
        top = stats.get("top_phrase") or {}
        text, n = top.get("text"), top.get("members")
        if text and isinstance(n, int):
            sents = [x for x in re.split(r"(?<=[.!?])\s+", line) if "synchroni" in x.lower() or fold(text) in fold(x)]
            tops.append({"day": day, "party": party, "printed": n, "rebuilt": rebuilt,
                         "in_line": any(re.search(rf"\b{n}\b", x) for x in sents),
                         "template": "Our most synchronized phrase, used by" in line,
                         "of_us": any(re.search(rf"\b{n} of us\b", x) for x in sents),
                         "phrase": text if page and fold(text) in page else None, **tally(day, party, text, cut)})


def diff(rows, basis):
    up = [r for r in rows if r[basis]["offices"] > r["printed"]]
    down = [r for r in rows if r[basis]["offices"] < r["printed"]]
    return {"rows": len(rows), "days": len({r["day"] for r in rows}), "different": len(up) + len(down),
            "different_days": len({r["day"] for r in up + down}), "higher": len(up), "lower": len(down),
            "different_in_line": sum(r["in_line"] for r in up + down),
            "under_three_offices": sum(r[basis]["offices"] < 3 for r in rows)}


def split(rows):
    return {name: {"then_rebuilt": diff([r for r in part if r["rebuilt"]], "then"),
                   "then_all": diff(part, "then"), "now": diff(part, "now"),
                   "now_not_rebuilt": diff([r for r in part if not r["rebuilt"]], "now")} for name, part in (
        ("all", rows), ("in_line", [r for r in rows if r["in_line"]]),
        ("through_2026-07-23", [r for r in rows if r["day"] <= "2026-07-23"]),
        ("from_2026-07-24", [r for r in rows if r["day"] > "2026-07-23"]))}


before = lambda rows: [r for r in rows if r["day"] <= LAST_DAY]  # noqa: E731
after = lambda rows: [r for r in rows if r["day"] > LAST_DAY]  # noqa: E731


def affected(rows):
    """Days with a number that differs: "then" where the party-day is rebuilt, "now" where it cannot be."""
    return sorted({r["day"] for r in rows if (REPO / "site/public/day" / f"{r['day']}.html").exists()
                   and r["then" if r["rebuilt"] else "now"]["offices"] != r["printed"]})


exact = {(p["day"], p["party"]) for p in pools if p["exact"]}
threads = collections.Counter()
for path in glob.glob(f"{REPO}/data/derived/manifest/post-*.json"):
    if os.path.basename(path)[5:-5] > LAST_DAY:
        continue
    body = json.dumps(read(path), ensure_ascii=False)
    live = "at://" in body
    threads["posted_days_with_top_phrase_number"] += live and bool(re.search(r"Most synchronized: .{0,160}? \d+ of us", body))
    threads["posted_days_with_a_claim_number"] += live and bool(re.search(r"\d+ of us (?:carried|said)", body))
result = {
    "affected_days": {"claims": affected(before(claims)),
                      "top_phrase": affected(before([t for t in tops if t["in_line"]]))},
    "release_count_exact": {name: sum((r["day"], r["party"]) in exact for r in before(rows)) for name, rows in (
        ("claims", claims), ("top_phrase", [t for t in tops if t["in_line"] and t["now"]["offices"]]))},
    "bluesky": dict(threads),
    "method": __doc__, "last_day_before_fix": LAST_DAY, "first_day_after_fix": FIRST_FIXED,
    "newest_observed_at": newest,
    "summary": {"claims": split(before(claims)), "claims_after_fix": split(after(claims))["all"],
                "top_phrase": split(before([t for t in tops if t["in_line"] and t["now"]["offices"]])),
                "top_phrase_words_not_in_any_release": sum(not t["now"]["offices"] for t in tops if t["in_line"]),
                "top_phrase_after_fix": split(after([t for t in tops if t["in_line"]]))["all"],
                "pool_check": {"rows": len([p for p in pools if p["printed_releases"] is not None]),
                               "rebuilt": sum(p["rebuilt"] for p in pools),
                               "then_equals_printed": sum(p["printed_releases"] == p["then"] for p in pools),
                               "now_equals_printed": sum(p["printed_releases"] == p["now"] for p in pools)}},
    "claims": claims, "top_phrase": tops, "pools": pools, "binding_2026-06-30_2026-07-14": binding}
json.dump(result, open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
print("last day", LAST_DAY, "first fixed", FIRST_FIXED, "newest", newest)
print(json.dumps(result["summary"], indent=1))
