"""Correction 22: releases credited to another member with the same surname.

  PY scripts/corrections_2026_12/names_and_totals_wrong_member.py --state <dl/state> --raw <dir> [--raw <dir> ...] --out <json>

Units: releases (raw records), day rows (one phrase on one day), phrase pages, receipts, page names.
A release is wrongly credited when its own web address is an official site the date-effective roster never
lists for the member upstream named, and lists for one other member on the release date
(pipeline/attribution.py). Raw folders are read in order; a month found in an earlier folder wins.
Published names are read from every committed version of site/public, newest to oldest.
Prints and stores member names, dates, hosts and published phrases only, never release text.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from pipeline import attribution as A, util  # noqa: E402

FIX_MERGE = "6eaa4a0a2"          # PR 15; no assembly had used the fix yet
PAIRS = {"C001129": "Mike Collins", "K000393": "John Kennedy"}
NAME = r"(Mike Collins|John Kennedy)"
BIO = {v: k for k, v in PAIRS.items()}


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8",
                          errors="replace").stdout


def surname(name: str | None) -> str:
    parts = [p for p in re.sub(r"[.,]", " ", name or "").split() if p.lower() not in {"jr", "sr", "ii", "iii", "iv"}]
    return util.fold_accents(parts[-1]).lower() if hasattr(util, "fold_accents") and parts else (parts[-1].lower() if parts else "")


def raw_records(folders):
    seen = set()
    for folder in folders:
        months = sorted(Path(folder).glob("*.jsonl"))
        for path in months:
            if path.name in seen:
                continue
            with path.open(encoding="utf-8") as handle:
                for line in handle:
                    if line.strip():
                        yield path.stem, json.loads(line)
        seen |= {p.name for p in months}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--raw", action="append", required=True)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    index = A._committed_index()
    names = index["names"]
    owners = collections.defaultdict(set)
    for host, rows in index["sites"].items():
        for _s, _e, bio, _iv in rows:
            owners[host].add(bio)

    def owner_on(host, day):
        return {b for s, e, b, _ in index["sites"].get(host, ()) if s <= day < e}

    # 1. Raw labels, whole archive.
    raw = collections.Counter()
    pairs, unresolved = collections.Counter(), collections.Counter()
    unresolved_dates = {}
    not_owner_that_day = collections.Counter()
    wrong_ids, wrong_urls, raw_id = {}, {}, {}
    for month, rec in raw_records(a.raw):
        raw["records"] += 1
        m = rec.get("member") or {}
        bio = (m.get("bioguide_id") or m.get("bioguide") or "").strip() or None
        url, day = (rec.get("url") or "").strip(), (rec.get("date") or "")[:10]
        host = A._host(url)
        fixed = A.correct(bio, url, day)
        if not bio:
            raw["unlabelled"] += 1
            raw["unlabelled_now_credited"] += bool(fixed)
            continue
        if fixed:
            raw["relabelled"] += 1
            pairs[(bio, fixed["bioguide"], host)] += 1
            wrong_urls[url] = (bio, fixed["bioguide"], day, host)
            if rec.get("text"):
                wrong_ids[util.statement_id(url, rec["text"])] = (bio, fixed["bioguide"], day, host)
            continue
        if bio in owners.get(host, ()):
            raw["label_matches_site"] += 1
            if day and bio not in owner_on(host, day) and owner_on(host, day):
                not_owner_that_day[(bio, tuple(sorted(owner_on(host, day))), host)] += 1
            continue
        key = (bio, host, tuple(sorted(owners.get(host, ()))))
        unresolved[key] += 1
        lo, hi = unresolved_dates.get(key, (day, day))
        unresolved_dates[key] = (min(lo, day), max(hi, day))
    same_name = [{"credited": names.get(b), "bioguide": b, "host": h, "site_listed_for": [names.get(o) for o in os_],
                  "releases": n, "dates": unresolved_dates[(b, h, os_)]}
                 for (b, h, os_), n in unresolved.most_common()
                 if any(surname(names.get(o)) == surname(names.get(b)) for o in os_)]
    other_member = [{"credited": names.get(b), "host": h, "site_listed_for": [names.get(o) for o in os_],
                     "releases": n, "dates": unresolved_dates[(b, h, os_)]}
                    for (b, h, os_), n in unresolved.most_common() if os_]
    nobody = collections.Counter()
    for (b, h, os_), n in unresolved.items():
        if not os_:
            nobody[h or "(no address)"] += n

    # 2. The statement store the site is built from now.
    store = collections.Counter()
    store_wrong, store_now = [], collections.Counter()
    url_of, store_after = {}, collections.Counter()
    now_by_host = collections.Counter()
    for line in gzip.open(Path(a.state) / "data/state/statements.jsonl.gz", "rt", encoding="utf-8"):
        r = json.loads(line)
        if str(r.get("lane")) != "1":
            continue
        store["releases"] += 1
        bio, url, day = r["member"]["bioguide"], r["url"], r["published_at"]
        host = A._host(url)
        url_of[r["id"]] = url
        if host in ("collins.senate.gov", "kennedy.house.gov"):
            now_by_host[(host, names.get(bio))] += 1
        if not bio:
            store["uncredited"] += 1
            continue
        if bio in owners.get(host, ()):
            store["credited_to_a_member_the_site_is_listed_for"] += 1
            on = owner_on(host, day)
            if on and bio not in on:
                store["credited_member_not_the_sites_owner_that_day"] += 1
                store_now[(names.get(bio), host)] += 1
        else:
            store_wrong.append([names.get(bio), host, day])
        if r["id"] in wrong_ids:
            w = wrong_ids[r["id"]]
            store["were_wrong_before_fix"] += 1
            store_after[(names[w[0]], names[w[1]])] += 1
            assert bio == w[1]
            if day >= "2026-06-30":
                store["were_wrong_and_dated_in_published_days"] += 1

    # 3. Day records (committed; never rewritten).
    day_rows, day_first = {}, []
    for path in sorted((REPO / "data/derived/days").glob("*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        surfaces = [("top_synchronized", d.get("top_synchronized") or []), ("duets", d.get("duets") or [])]
        surfaces += [("sync_by_party", rows or []) for rows in (d.get("sync_by_party") or {}).values()]
        for label, rows in surfaces:
            for row in rows:
                fs = row.get("first_seen") or {}
                w = wrong_ids.get(fs.get("statement"))
                if w and fs.get("bioguide") == w[0]:
                    item = day_rows.setdefault((path.stem, row["ngram"]), {
                        "day": path.stem, "phrase": row["ngram"], "printed_or_stored": names[w[0]], "right": names[w[1]],
                        "release_date": w[2], "evidence_host": w[3], "tables": []})
                    if label not in item["tables"]:
                        item["tables"].append(label)
        for party, line in (d.get("daily_lines") or {}).items():
            top = (line.get("stats") or {}).get("top_phrase") or {}
            if top.get("first_sayer") in BIO:
                seen = [r["first_seen"].get("statement") for _l, rows in surfaces for r in rows
                        if r["ngram"] == top["text"] and r.get("first_seen")]
                ids = sorted(set(filter(None, seen)))
                hosts = sorted({(wrong_ids[i][3] if i in wrong_ids else A._host(url_of.get(i))) for i in ids})
                day_first.append({"day": path.stem, "party": party, "phrase": top["text"], "stored_first": top["first_sayer"],
                                  "named_in_line": top["first_sayer"] in str(line.get("composite")),
                                  "first_statement_ids": ids, "evidence_hosts": hosts})

    # 4. Names readers saw: every committed version of site/public.
    commits = git("log", "--format=%h %cI", "--", "site/public").split("\n")
    commits = [c.split(" ") for c in commits if c]
    seen_snips, printed = set(), {}
    pattern = r".{0,900}" + NAME.replace("(", "(", 1) + r".{0,420}"
    phrase_first = {}

    def note(kind, page, name, commit, when, **extra):
        key = (kind, page, name, extra.get("host"), extra.get("url"))
        row = printed.setdefault(key, {"kind": kind, "page": page, "name": name, "last_seen": when, **extra})
        row["first_seen"] = when
        row.setdefault("last_commit", commit)

    for commit, when in commits:
        out = git("grep", "-E", NAME, commit, "--", "site/public")
        for line in out.split("\n"):
            if not line:
                continue
            _c, page, text = line.split(":", 2)
            page = page.replace("site/public/", "")
            for m in re.finditer(NAME, text):
                before, after = text[max(0, m.start() - 700):m.start()], text[m.end():m.end() + 500]
                name = m.group(1)
                link = re.match(r"\s*\(R-(?:GA|LA)\)[^<]*(?:<span[^>]*>[^<]*</span>)?[^<]*<a href=\"([^\"]+)\"", after)
                if link:
                    url = link.group(1)
                    note("receipt" if page.startswith("phrases/") else "citation", page, name, commit, when,
                         host=A._host(url), wrong=BIO[name] not in owners.get(A._host(url), ()))
                    continue
                label = re.search(r"(first observed office|tied observations):[^<]*$", before)
                if label:
                    slug = page.split("/")[-1][:-5]
                    if (commit, slug) not in phrase_first:
                        phrase_first[(commit, slug)] = json.loads(
                            git("show", f"{commit}:data/derived/phrases/{slug}.json") or "{}")
                    p = phrase_first[(commit, slug)]
                    fs = p.get("first_seen") or {}
                    sid = fs.get("statement") if fs.get("bioguide") == BIO[name] else None
                    host = wrong_ids[sid][3] if sid in wrong_ids else A._host(url_of.get(sid)) or None
                    note(label.group(1), page, name, commit, when, host=host, phrase=p.get("ngram"), date=fs.get("date"),
                         wrong=None if host is None else BIO[name] not in owners.get(host, ()))
                    continue
                tail = re.sub(r"<[^>]+>", " ", before)[-160:]
                note("sentence", page, name, commit, when, url=tail if "first recorded" in tail else "other mention")
    rows = sorted(printed.values(), key=lambda r: (r["kind"], r["page"]))

    head = git("rev-parse", "--short", "HEAD").strip()
    report = {
        "command": "names_and_totals_wrong_member.py --state <S/state> --raw <S/raw/.../congress-press> --raw H:/onscript-data/raw/congress-press",
        "repo_commit": head, "fix_merge": FIX_MERGE, "raw_folders": ["/".join(Path(r).parts[-2:]) for r in a.raw],
        "raw": {**raw, "wrong_labels": [{"label": names[b], "right": names[o], "host": h, "releases": n}
                                        for (b, o, h), n in pairs.most_common()],
                "distinct_wrong_addresses": len(wrong_urls),
                "still_mismatched_same_surname": same_name,
                "still_mismatched_site_of_another_member": other_member,
                "still_mismatched_site_of_no_listed_member": nobody.most_common(40),
                "label_ok_but_site_listed_for_someone_else_that_day": [
                    {"credited": names.get(b), "owner_then": [names.get(o) for o in os_], "host": h, "releases": n}
                    for (b, os_, h), n in not_owner_that_day.most_common()]},
        "store": {**store, "were_wrong_by_pair": [[*k, n] for k, n in store_after.items()],
                  "now_on_the_two_sites": [[*k, n] for k, n in now_by_host.items()],
                  "credited_against_every_listing": store_wrong,
                  "credited_member_not_owner_that_day": [[*k, n] for k, n in store_now.items()]},
        "day_records": {"rows": sorted(day_rows.values(), key=lambda r: (r["day"], r["phrase"])),
                        "distinct_rows": len(day_rows), "days": len({k[0] for k in day_rows}),
                        "daily_line_top_phrase_first": day_first},
        "printed_names": rows, "site_versions_read": len(commits),
    }
    a.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report["raw"].items()}, ensure_ascii=False)[:9000])
    print(json.dumps(report["store"], ensure_ascii=False)[:3000])
    print("day rows", len(day_rows), "days", report["day_records"]["days"], json.dumps(day_first))
    print(collections.Counter((r["kind"], r["name"], r.get("wrong")) for r in rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
