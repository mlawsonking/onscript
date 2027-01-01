"""Correction 22, part 3: what the first script leaves open.

  PY scripts/corrections_2026_12/names_and_totals_member_checks.py --raw <dir> [--raw <dir>] --state <dl/state> --out <json>

1. Releases whose address is an archive.org copy: the address inside the copy is compared with the credited
   member's official sites. 2. Releases credited to a member who was not serving when the release is dated.
3. Stored phrase records and evidence receipts, before the fix (6eaa4a0a2) and now, by the first release's address.
4. For the names given as "tied", every release of the named member on that day that holds the phrase, with its site.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).parent))
from names_and_totals_party_effect import tree  # noqa: E402
from names_and_totals_wrong_member import PAIRS, raw_records, surname  # noqa: E402
from pipeline import attribution as A, phrases, util  # noqa: E402

BEFORE = "6eaa4a0a2"


def show(commit, path):
    return json.loads(subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:{path}"], capture_output=True,
                                     encoding="utf-8", check=True).stdout)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", action="append", required=True)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    index = A._committed_index()
    names, sites, terms = index["names"], index["sites"], index["terms"]
    owners = {h: {b for _s, _e, b, _ in rows} for h, rows in sites.items()}
    records = {c: tree(c) for c in (BEFORE, "HEAD")}
    printed = json.loads((REPO / "docs/corrections-2026-12/names-wrong-member.json").read_text(encoding="utf-8"))["printed_names"]
    pages = {r["page"].split("/")[-1][:-5] for r in printed if r["page"].startswith("phrases/")
             and r["kind"] not in ("receipt",)}
    ties = {}
    for slug in pages:
        rec = records[BEFORE].get(slug) or records["HEAD"].get(slug) or {}
        if rec.get("ngram"):
            ties[slug] = (rec["ngram"], (rec.get("first_seen") or {}).get("date"))
    dates = {d for _g, d in ties.values()}
    # Day records that list one of the two names as tied for first, not as the first-named member.
    tie_rows = {}
    for path in sorted((REPO / "data/derived/days").glob("*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        rows = [*(d.get("top_synchronized") or []), *(d.get("duets") or []),
                *(r for v in (d.get("sync_by_party") or {}).values() for r in v or [])]
        for row in rows:
            fs = row.get("first_seen") or {}
            for bio in set(fs.get("tie") or []) & set(PAIRS) - {fs.get("bioguide")}:
                tie_rows[(path.stem, row["ngram"], bio)] = fs["date"]
    dates |= set(tie_rows.values())
    row_hosts = collections.defaultdict(set)
    wrapped, wrapped_bad = collections.Counter(), collections.Counter()
    out_of_term, off_day, wrong, tie_hits = collections.Counter(), [], {}, collections.defaultdict(set)
    other = collections.Counter()
    for _m, rec in raw_records(a.raw):
        m = rec.get("member") or {}
        bio, url, day = (m.get("bioguide_id") or "").strip() or None, (rec.get("url") or "").strip(), (rec.get("date") or "")[:10]
        host = A._host(url)
        if not bio:
            continue
        fix = A.correct(bio, url, day)
        if fix and rec.get("text"):
            wrong[util.statement_id(url, rec["text"])] = (bio, fix["bioguide"], day, host)
        if host == "web.archive.org":
            inner = re.search(r"/web/[^/]+/(https?:/+.*)", url)
            h = A._host(re.sub(r"^(https?):/+", r"\1://", inner.group(1))) if inner else ""
            if bio in owners.get(h, ()):
                wrapped["match"] += 1
            else:
                wrapped["other"] += 1
                wrapped_bad[(names.get(bio) or bio, h, tuple(sorted(names.get(b) or b for b in owners.get(h, ()))))] += 1
        elif bio not in owners.get(host, ()) and not fix:
            other[(host, names.get(bio) or bio)] += 1
        who = fix["bioguide"] if fix else bio
        if day and who in names and not any(s <= day < e for s, e, _c in terms.get(who, ())):
            on = {b for s, e, b, _ in sites.get(host, ()) if s <= day < e}
            out_of_term[(names[who], host, "site then listed for " + ", ".join(names[b] for b in on) if on else "no one listed then")] += 1
            if on and who not in on and surname(names[who]) in {surname(names[b]) for b in on}:
                off_day.append([names[who], sorted(names[b] for b in on), host, day, url.split("/")[-1][:120]])
        if bio in PAIRS and day in dates and rec.get("text"):
            grams = {g for g, _n in phrases._doc_ngrams(rec["text"], hold_person_spans=False)}
            for key, date in tie_rows.items():
                if key[2] == bio and date == day and key[1] in grams:
                    row_hosts[key].add(host)
            for slug, (gram, date) in ties.items():
                if date == day and gram in grams:
                    tie_hits[(slug, PAIRS[bio])].add(host)
    stored = {}
    for c, recs in records.items():
        rows = []
        for slug, rec in recs.items():
            fs = rec.get("first_seen") or {}
            w = wrong.get(fs.get("statement"))
            if w and fs.get("bioguide") == w[0]:
                rows.append({"slug": slug, "phrase": rec.get("ngram"), "stored": names[w[0]], "right": names[w[1]], "date": w[2], "host": w[3]})
        ev = show(c, "data/derived/phrase-evidence.json")["phrases"]
        bad = [[s, r["member"], names[next(iter(owners[A._host(r["url"])]))] if A._host(r["url"]) in owners else None, r["date"], A._host(r["url"])]
               for s, e in ev.items() for r in e.get("receipts") or []
               if r.get("member") in PAIRS.values() and r.get("url")
               and {v: k for k, v in PAIRS.items()}[r["member"]] not in owners.get(A._host(r["url"]), ())]
        stored[c] = {"first_use_rows": rows, "receipts": bad,
                     "receipts_by_name": dict(collections.Counter(b[1] for b in bad)), "receipt_pages": len({b[0] for b in bad})}
    tied = [{"day": k[0], "phrase": k[1], "tied_name": PAIRS[k[2]], "date": v, "evidence_hosts": sorted(row_hosts[k]),
             "wrong": bool(row_hosts[k]) and not any(k[2] in owners.get(h, ()) for h in row_hosts[k])}
            for k, v in sorted(tie_rows.items())]
    same_surname_wrapped = [[*k[:2], list(k[2]), n] for k, n in wrapped_bad.items()
                            if any(surname(k[0]) == surname(o) for o in k[2])]
    report = {"command": "names_and_totals_member_checks.py", "day_rows_naming_a_tied_member": tied,
              "day_rows_tied_wrong": sum(r["wrong"] for r in tied), "archive_copies": dict(wrapped),
              "archive_copies_not_matching": [[*k[:2], list(k[2]), n] for k, n in wrapped_bad.most_common(60)],
              "archive_copies_same_surname": same_surname_wrapped,
              "other_addresses_by_host_and_member": [[*k, n] for k, n in other.most_common() if k[0] not in
                                                     ("speaker.gov", "majorityleader.gov", "republicanleader.senate.gov")][:80],
              "leadership_sites": [[*k, n] for k, n in other.most_common() if k[0] in
                                   ("speaker.gov", "majorityleader.gov", "republicanleader.senate.gov")],
              "dated_outside_the_members_terms": sum(out_of_term.values()),
              "dated_outside_terms_site_listed_for_another": [[*k, n] for k, n in out_of_term.most_common() if "for" in k[2] and "no one" not in k[2]],
              "dated_outside_terms_same_surname": len(off_day), "same_surname_examples_not_murphy": [r for r in off_day if "murphy" not in r[2]],
              "stored_phrase_records": stored,
              "names_on_phrase_pages": [{"slug": s, "phrase": ties[s][0], "date": ties[s][1], "name": n, "hosts_that_day": sorted(h)}
                                        for (s, n), h in sorted(tie_hits.items())]}
    a.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for k, v in report.items():
        if k == "stored_phrase_records":
            for c in v:
                print(c, len(v[c]["first_use_rows"]), collections.Counter(r["stored"] for r in v[c]["first_use_rows"]), v[c]["receipts_by_name"], v[c]["receipt_pages"])
            print(v["HEAD"])
        elif isinstance(v, list):
            print("##", k, len(v)); [print("  ", x) for x in v[:40]]
        else:
            print(k, v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
