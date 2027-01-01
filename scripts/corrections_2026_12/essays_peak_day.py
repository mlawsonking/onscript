"""Essay corrections, 2026-12-30: how many offices used each receipt phrase on its peak day.

The essay great-intensification prints four peak-day counts (43, 32, 61, 28) and calls them offices.
This script counts the same four days several ways, so the printed word can be matched to a count:

  offices            distinct member offices of the leading party whose release that day has the
                     phrase as a run of words (July snapshot, legacy lane)
  offices_engine     the same, with the project's own tokenizer (phrases must sit in one sentence)
  units_current      source units with the current unit key (phrases._unit_key): releases that count
                     as one document count once
  units_july         the same through the July 2026 code that built the essay's series; only with
                     --july-root (a `git archive cd6e2e54c pipeline data/reference` directory)

Checks on every office counted: party on the peak day in data/reference/date-effective-roster.json,
whether the site that published the release is the labelled member's own, pipeline/attribution.py
(the same-surname repair), and surnames shared by two counted or serving members.

Run: C:/ProgramData/miniconda3/python.exe scripts/corrections_2026_12/essays_peak_day.py \
       --data H:/onscript-data --out docs/corrections-2026-12/essays-peak-day.json [--july-root DIR]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unicodedata
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CUTOFF = "2026-07-10T23:59:59"          # the July snapshot rule of scripts/audit_b/corpus.py
PAD = 3                                  # days either side given to the document grouping
RECEIPTS = [("the employer mandate", "R", "2013-07-17", 43),
            ("50th anniversary of the march on", "D", "2013-08-28", 32),
            ("an additional 13 weeks of", "D", "2020-03-27", 61),
            ("nomination of judge", "R", "2020-09-26", 28)]
TOK = re.compile(r"[a-z0-9']+")


def load(data: Path, peak: str, *, every_source: bool = False) -> list[dict]:
    day = date.fromisoformat(peak)
    days = {(day + timedelta(days=i)).isoformat() for i in range(-PAD, PAD + 1)}
    rows = []
    for month in sorted({d[:7] for d in days}):
        with (data / "raw" / "congress-press" / f"{month}.jsonl").open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                r = json.loads(line)
                if (r.get("date") or "")[:10] not in days:
                    continue
                if every_source or (r.get("date_source") == "legacy"
                                    and (r.get("collected_at") or "")[:19] <= CUTOFF):
                    rows.append(r)
    return rows


def has(text: str, phrase: str) -> bool:
    return f" {phrase} " in " " + " ".join(TOK.findall((text or "").lower())) + " "


def units(root: Path, data: Path, use_roster: bool) -> dict:
    """Offices and units per phrase through the pipeline code found under `root`."""
    sys.path.insert(0, str(root))
    from pipeline import normalize, phrases
    table = json.loads((REPO / "data/reference/date-effective-roster.json").read_text(encoding="utf-8"))
    out = {}
    for phrase, party, peak, _printed in RECEIPTS:
        kwargs = {"run_id": "corrections"}
        if use_roster:
            kwargs["roster"] = roster_on(table, peak)
        stmts = normalize.normalize_records(load(data, peak), **kwargs)
        keys, offices, groups = set(), set(), defaultdict(set)
        for s in stmts:
            m = s.get("member") or {}
            if s["published_at"] != peak or m.get("party") != party or s.get("syndicated"):
                continue
            if use_roster:
                grams = phrases._doc_ngrams(s["text"], s, hold_person_spans=False)
            else:
                grams = phrases._doc_ngrams(s["text"])
            if (phrase, len(phrase.split())) not in grams:
                continue
            key = s.get("joint_group") or m.get("bioguide") or s["id"]
            keys.add(key)
            offices.add(m.get("bioguide"))
            if s.get("joint_group"):
                groups[key].add(m.get("bioguide"))
        out[phrase] = {"units": len(keys), "offices": len(offices),
                       "grouped_documents": sorted((k.split(":")[0], len(v)) for k, v in groups.items())}
    return out


def roster_on(table: dict, day: str) -> dict:
    """{bioguide: {name, party, chamber, state}} for members serving on `day`."""
    got = {}
    for bio, row in table["offices"].items():
        for iv in row["intervals"]:
            if iv["start"] <= day < (iv["end_exclusive"] or "9999"):
                got[bio] = {"name": row["name"], "party": iv["party"][0], "state": iv["state"],
                            "chamber": iv["chamber"].lower()}
    return got


def original_url(url: str) -> str:
    """The office address inside a web.archive.org link, or the link itself."""
    inner = re.search(r"web\.archive\.org/web/[^/]+/(.+)", url or "")
    if not inner:
        return url or ""
    return inner.group(1) if inner.group(1).startswith("http") else "http://" + inner.group(1)


def surname(name: str) -> str:
    name = "".join(c for c in unicodedata.normalize("NFD", name) if not unicodedata.combining(c))
    words = [w for w in re.findall(r"[a-z'-]+", name.lower()) if w not in {"jr", "sr", "ii", "iii"}]
    return words[-1] if words else ""


def checks(data: Path) -> dict:
    sys.path.insert(0, str(REPO))
    from pipeline import attribution
    table = json.loads((REPO / "data/reference/date-effective-roster.json").read_text(encoding="utf-8"))
    out = {}
    for phrase, party, peak, printed in RECEIPTS:
        serving = roster_on(table, peak)
        by_surname = defaultdict(set)
        for bio, row in serving.items():
            by_surname[surname(row["name"])].add(bio)
        offices, texts, other, releases = {}, set(), set(), 0
        problems = {"party_differs_from_roster": [], "not_serving_on_day": [], "reattributed": [],
                    "site_does_not_carry_surname": []}
        for r in load(data, peak):
            if (r.get("date") or "")[:10] != peak or not has(r.get("text"), phrase):
                continue
            m = r.get("member") or {}
            bio, label = m.get("bioguide_id"), (m.get("party") or "")[:1].upper()
            if not bio:
                continue
            if label != party:
                other.add(bio)
                continue
            releases += 1
            texts.add(" ".join(TOK.findall(r["text"].lower())))
            url = original_url(r.get("url"))
            host = attribution._host(url)
            offices.setdefault(bio, {"name": m.get("name"), "sites": set()})["sites"].add(host)
            owner = attribution.correct(bio, url, peak)
            row = serving.get(bio)
            if owner:
                problems["reattributed"].append([bio, owner["bioguide"], host])
            if not row:
                problems["not_serving_on_day"].append(bio)
            elif row["party"] != party:
                problems["party_differs_from_roster"].append(bio)
            if surname(m.get("name") or "").replace("'", "").replace("-", "") not in host.replace("-", ""):
                problems["site_does_not_carry_surname"].append([m.get("name"), host])
        shared = {n: sorted(by_surname[n]) for n in {surname(o["name"]) for o in offices.values()}
                  if len(by_surname[n]) > 1}
        out[phrase] = {
            "peak_day": peak, "party": party, "printed": printed, "offices": len(offices),
            "releases": releases, "distinct_texts": len(texts), "other_party_offices": len(other),
            "problems": problems,
            "shared_surnames": {n: {"serving": ids, "counted": sorted(set(ids) & set(offices)),
                                    "sites": sorted({h for i in ids if i in offices for h in offices[i]["sites"]})}
                                for n, ids in sorted(shared.items())},
            "members": sorted(o["name"] for o in offices.values())}
    return out


def every_source(data: Path) -> dict:
    """The same office count over every source on disk, with no snapshot cutoff. The offices the
    essay's own source does not hold are listed with their lane, site and roster party."""
    sys.path.insert(0, str(REPO))
    from pipeline import attribution
    table = json.loads((REPO / "data/reference/date-effective-roster.json").read_text(encoding="utf-8"))
    out = {}
    for phrase, party, peak, _printed in RECEIPTS:
        serving, own, extra, snapshot = roster_on(table, peak), set(), defaultdict(list), set()
        for r in load(data, peak, every_source=True):
            m = r.get("member") or {}
            bio = m.get("bioguide_id")
            if (r.get("date") or "")[:10] != peak or not bio or not has(r.get("text"), phrase):
                continue
            url = original_url(r.get("url"))
            owner = attribution.correct(bio, url, peak)
            label = owner["party"] if owner else (m.get("party") or "")[:1].upper()
            bio = owner["bioguide"] if owner else bio
            if label != party:
                continue
            old = (r.get("collected_at") or "")[:19] <= CUTOFF
            if old:
                snapshot.add(bio)
            if old and r.get("date_source") == "legacy":
                own.add(bio)
            else:
                row = serving.get(bio) or {}
                extra[bio].append([m.get("name"), r.get("date_source"), attribution._host(url),
                                   row.get("party"), bool(owner)])
        added = {b: rows for b, rows in extra.items() if b not in own}
        out[phrase] = {"offices_every_source": len(own | set(added)),
                       "offices_every_source_july_snapshot": len(snapshot),
                       "offices_only_in_other_sources": sorted((rows[0] for rows in added.values()),
                                                               key=lambda x: str(x[0]))}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--july-root", type=Path)
    ap.add_argument("--units-only", type=Path, help=argparse.SUPPRESS)
    ap.add_argument("--with-roster", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.units_only:
        print(json.dumps(units(a.units_only, a.data, a.with_roster)))
        return

    def run(root: Path, *extra: str) -> dict:
        done = subprocess.run([sys.executable, __file__, "--data", str(a.data), "--units-only", str(root),
                               *extra], capture_output=True, text=True, check=True)
        return json.loads(done.stdout.strip().splitlines()[-1])

    rows = checks(a.data)
    every = every_source(a.data)
    current = run(REPO, "--with-roster")
    july = run(a.july_root) if a.july_root else {}
    for phrase, row in rows.items():
        row.update(every[phrase])
        row["offices_engine"] = current[phrase]["offices"]
        row["units_current"] = current[phrase]["units"]
        row["grouped_documents_current"] = current[phrase]["grouped_documents"]
        if july:
            row["units_july"] = july[phrase]["units"]
            row["offices_engine_july"] = july[phrase]["offices"]
            row["grouped_documents_july"] = july[phrase]["grouped_documents"]
    report = {"estimator": "distinct member offices of the leading party with the phrase in a release dated the peak day",
              "unit": "member office (bioguide id); units_* count a shared document once",
              "window": "each peak day; grouping sees 3 days either side",
              "denominator": "legacy-lane releases of the leading party that day",
              "source": "raw/congress-press monthly files, records collected by 2026-07-10",
              "command": "scripts/corrections_2026_12/essays_peak_day.py", "receipts": rows}
    text = json.dumps(report, indent=1, ensure_ascii=False)
    if a.out:
        a.out.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
