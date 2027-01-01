"""Phrase counts with and without the shared-letter rule, for corrections 25 and 29 (2026-12-30).

Reads the public statement store and recounts every phrase that has a page or sits in a published day table. Every
use counts, capitalized or not. Per phrase, day and party it stores:
  caps     independent sources when near-identical letters are NOT joined (PR 19 alone)
  now      independent sources when they are joined (PR 19 + PR 22, the rules on main)
  offices  distinct offices
  plain    as caps, but only uses the old hold would have counted (none inside a run of capitalized words)
with a second set, *_then, restricted to releases collected by CUT (the last job before both changes first ran).
"either" holds the counts under today's rules with the straight and the curly apostrophe read as one character.
Both changes first ran in the same job, so only a recount can tell their effects apart. The counts from before both
changes are the printed pages themselves, in git. The privacy gate is not called: the hold on possible names decides
only what may be listed, and this script lists nothing new. Uses that touch a withheld name are not removed here.

  python scripts/corrections_2026_12/lines_and_feed_phrase_pages.py STATE_DIR WORK.json
STATE_DIR holds statements.jsonl.gz; the roster beside it is ../reference/roster.json. WORK.json is a scratch file read by lines_and_feed_report.py: counts, statement
ids and published phrases, no statement text.
"""
import gzip
import json
import re
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline import boilerplate, document_families, normalize, phrases, privacy  # noqa: E402

TARGETS, FOLDED, ALLOW, NAMES = set(), set(), [], {}
CUT = "2026-12-27T11:45:31Z"


def targets():
    out = set()
    for path in (ROOT / "data/derived/phrases").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if path.stem != "top" and data.get("ngram"):
            out.add(data["ngram"])
    for path in (ROOT / "data/derived/days").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        tables = list((data.get("sync_by_party") or {}).values()) + [data.get("top_synchronized") or []]
        out |= {row["ngram"] for rows in tables for row in rows or [] if isinstance(row, dict) and row.get("ngram")}
    return out


def _init(wanted, roster_map):
    global TARGETS, FOLDED, ALLOW, NAMES
    TARGETS = wanted
    FOLDED = {boilerplate.fold_token(g) for g in wanted if boilerplate.fold_token(g) != g or "'" in g}
    allow = json.loads((ROOT / "data/reference/privacy-allowlist.json").read_text(encoding="utf-8"))["allow"]
    ALLOW = [privacy._normalized_words(v) for v in allow]
    NAMES = privacy._roster_names(roster_map)


def capital_runs(text, author):
    """Runs of two to five capitalized words that no public record explains: the part of privacy.person_spans that
    needs only public files. The masked-name part needs the salt and is not attempted. Only positions leave here."""
    def word(t):
        return t.group(0).strip(".'’-")
    tokens, i, out = list(privacy._PERSON_TOKEN.finditer(text)), 0, []
    while i < len(tokens):
        j = i + 1
        if word(tokens[i])[:1].isupper():
            while j < len(tokens) and j - i < 5:
                nxt = word(tokens[j])
                if (not re.fullmatch(r"[\s.]*", text[tokens[j - 1].end():tokens[j].start()]) or not nxt
                        or not (nxt[0].isupper() or nxt.casefold() in privacy._NAME_PARTICLES)):
                    break
                j += 1
        if j - i >= 2:
            start, words = tokens[i].start(), tuple(word(t).lower() for t in tokens[i:j])
            titled = words[0] in privacy._TITLE_TOKENS
            bare = words[1:] if titled else words
            known = NAMES.get(bare)
            official = known and (known == author or titled or privacy._OFFICE_TITLE.search(text[max(0, start - 32):start]))
            if not official and not any(privacy._contains_run(a, bare) or privacy._contains_run(bare, a) for a in ALLOW):
                out.append((start, tokens[j - 1].end()))
        i = j
    return out


def capital_only(stmt, grams):
    """The phrases of `grams` whose every use in this release touches a run of capitalized words."""
    text = stmt.get("text", "")
    held, left = phrases._held_prefix(text, capital_runs(text, (stmt.get("member") or {}).get("bioguide"))), set(grams)
    if not held[-1]:
        return []
    sizes = {len(g.split()) for g in grams}
    for toks in phrases._sentence_token_spans(text):
        for n in sizes:
            for i in range(len(toks) - n + 1):
                if held[toks[i + n - 1][2]] <= held[toks[i][1]]:
                    left.discard(" ".join(t[0] for t in toks[i:i + n]))
    return sorted(left)


def _scan(line):
    stmt = json.loads(line)
    if not phrases._lane_party(stmt):
        return None
    grams = phrases._doc_ngrams(stmt.get("text", ""), stmt, hold_person_spans=False)
    found = [g for g, _n in grams if g in TARGETS]
    either = sorted({boilerplate.fold_token(g) for g, _n in grams if "'" in g or "’" in g} & FOLDED)
    return stmt["id"], found, capital_only(stmt, found) if found else [], either


def groups_without_letters(rows, roster_map):
    """{id: joint_group} for releases now in a shared letter, as the families stood before PR 22.

    A shared letter only ever merges whole earlier families, so running the earlier steps on its members alone
    gives the earlier families back."""
    rows = [{**r, "joint_group": None, "document_family": None} for r in rows]
    by_sig = defaultdict(list)
    for r in rows:
        if r["member"].get("bioguide"):
            by_sig[normalize._joint_signature(r["published_at"], r["text"])].append(r)
    for sig, members in by_sig.items():
        if len({r["member"]["bioguide"] for r in members}) > 1:
            for r in members:
                r["joint_group"] = "joint:" + sig[:24]
    keep = document_families._apply_shared_letters
    document_families._apply_shared_letters = lambda _rows: 0
    try:
        document_families.apply_families(rows, roster_map)
    finally:
        document_families._apply_shared_letters = keep
    return {r["id"]: r["joint_group"] for r in rows}


def main(state, work):
    wanted = targets()
    roster_map = json.loads((Path(state).parent / "reference" / "roster.json").read_text(encoding="utf-8"))
    roster_map = roster_map.get("members", roster_map)
    path = Path(state) / "statements.jsonl.gz"
    meta, letters = {}, []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            s = json.loads(line)
            m = s.get("member") or {}
            meta[s["id"]] = {"day": s["published_at"], "party": m.get("party"), "bio": m.get("bioguide"),
                             "now": s.get("joint_group"), "lane_party": phrases._lane_party(s),
                             "seen": s.get("observed_at")}
            if (s.get("document_family") or {}).get("duplicate_class") == "shared_letter":
                letters.append(s)
    earlier = groups_without_letters(letters, roster_map)
    for sid, row in meta.items():
        row["before"] = earlier.get(sid, row["now"])
    hits, only, either = {}, {}, {}
    with Pool(12, _init, (wanted, roster_map)) as pool, gzip.open(path, "rt", encoding="utf-8") as f:
        for got in pool.imap(_scan, f, chunksize=100):
            if got and got[1]:
                hits[got[0]] = got[1]
                if got[2]:
                    only[got[0]] = got[2]
            if got and got[3]:
                either[got[0]] = got[3]
    counts = defaultdict(lambda: defaultdict(dict))
    sets = defaultdict(set)
    for sid, grams in hits.items():
        m = meta[sid]
        before, now = (m[k] or m["bio"] or sid for k in ("before", "now"))
        then, held = (m["seen"] or "") <= CUT, set(only.get(sid, ()))
        for gram in grams:
            key = (gram, m["day"], m["lane_party"])
            for rule, unit in (("caps", before), ("now", now), ("offices", m["bio"]),
                               ("plain", None if gram in held else before)):
                if unit:
                    sets[key + (rule,)].add(unit)
                    if then:
                        sets[key + (rule + "_then",)].add(unit)
    for sid, grams in either.items():
        m = meta[sid]
        for gram in grams:
            sets[(gram, m["day"], m["lane_party"], "either")].add(m["now"] or m["bio"] or sid)
    for (gram, day, party, rule), units in sets.items():
        counts[gram].setdefault(day, {}).setdefault(party, {})[rule] = len(units)
    Path(work).write_text(json.dumps({"targets": len(wanted), "meta": meta, "counts": counts,
                                      "hits": hits, "capital_only": only, "either": either}), encoding="utf-8")
    print(len(wanted), "phrases", len(meta), "statements", len(letters), "in shared letters", len(hits), "with a hit")


if __name__ == "__main__":
    main(*sys.argv[1:3])
