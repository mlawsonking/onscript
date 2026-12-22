"""Draw a sealed sample. usage: sample.py NORM_DIR OUT_DIR pilot|full [per_cell] [--skip SAMPLE.jsonl ...]

--skip leaves out every statement of an earlier sample, so a new test never reuses one that was already read.

Unit = one document family (joint and cosigned copies count once, by the project's own family code).
Offices are drawn evenly inside each party x chamber x period cell, so a busy office cannot fill it.
Every unit keeps the numbers needed to weight it back to all releases or to all offices.
"""
import collections, glob, os, re, sys
from pathlib import Path
import json
import common

SEED = "onscript-close-read-v1"
OFFICE_CAP = 12   # full run only: most statements one office can give one half-year
START, END = "2021-01-03", "2026-12-22"
HINTS = {
 "IMM1": r"border wall|border patrol|deport|remain in mexico|title 42|immigration enforcement", "IMM2": r"\bdaca\b|dreamers|temporary protected status|path(way)? to citizenship",
 "TAX1": r"tax cuts|no tax on tips|tax relief|lower taxes", "TAX2": r"billionaires?.{0,80}tax|fair share|wealthy.{0,60}tax", "SPD1": r"reckless spending|out-of-control spending|balanced budget|cut spending|spending cuts",
 "HEA1": r"premium tax credit|affordable care act|medicaid expansion", "HEA2": r"medicaid.{0,60}(cut|work requirement)|(cut|work requirement).{0,60}medicaid", "HEA3": r"insulin|negotiate.{0,60}drug|drug price",
 "ABO1": r"abortion|pro-life|roe v", "GUN1": r"assault weapon|background check|gun violence|second amendment|firearm", "CRI1": r"defund the police|cops (grant|program)|byrne", "EDU1": r"school choice|voucher|education savings",
 "EDU2": r"student (loan )?debt|loan forgiveness", "ENE1": r"keystone|oil and gas|drilling|fossil fuel|pipeline", "ENE2": r"clean energy|climate crisis|greenhouse|emissions", "ISR1": r"iron dome|aid to israel|weapons to israel|military (aid|assistance).{0,40}israel",
 "UKR1": r"aid (to|for) ukraine|ukraine.{0,80}(aid|assistance|weapons|supplemental)", "CHN1": r"tiktok|chinese communist party|ccp|farmland.{0,60}chin", "TEC1": r"section 230|kids online safety|artificial intelligence|social media companies|data privacy",
 "LAB1": r"minimum wage|pro act|unioniz|collective bargaining", "ELE1": r"save act|voter id|proof of citizenship|noncitizen", "ELE2": r"voting rights act|john lewis voting|for the people act|voter suppression", "COU1": r"court.{0,60}(term limits|expan|pack|ethics)",
 "TRA1": r"tariff", "GOV1": r"\bdoge\b|usaid|department of education.{0,80}(clos|dismantl|eliminat)|federal workforce|mass firings", "LAW1": r"big beautiful bill|big,? ugly|h\.?r\.? ?1\b", "LAW2": r"inflation reduction act|build back better",
 "LAW3": r"infrastructure law|infrastructure investment and jobs", "LAW4": r"laken riley",
}
HINTS = {k: re.compile(v, re.I | re.S) for k, v in HINTS.items()}


def rank(*parts):
    return common.sha("|".join((SEED,) + tuple(map(str, parts))))


def load_units(norm_dir):
    fam, stats, seen = collections.defaultdict(list), collections.Counter(), set()
    for f in sorted(glob.glob(os.path.join(norm_dir, "*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            s = json.loads(l)
            stats["statements"] += 1
            day, m = s["published_at"], s["member"]
            if s["id"] in seen: stats["repeat_id"] += 1; continue
            seen.add(s["id"])
            if not START <= day <= END: stats["outside_window"] += 1; continue
            if not (m["bioguide"] and m["party"] and m["chamber"]): stats["no_member_data"] += 1; continue
            if s["syndicated"]: stats["syndicated"] += 1; continue
            if len(s["text"].split()) < 25: stats["under_25_words"] += 1; continue
            fid = (s.get("document_family") or {}).get("family_id") or s["joint_group"] or s["id"]
            fam[fid].append({k: s[k] for k in ("id", "url", "title", "text", "published_at")} | {"m": m})
    units = []
    for fid, rows in fam.items():
        rows.sort(key=lambda r: rank("rep", r["id"]))
        r = rows[0]
        parties = sorted({x["m"]["party"] for x in rows})
        units.append({"unit": fid, "id": r["id"], "url": r["url"], "title": r["title"], "text": r["text"],
                      "date": r["published_at"], "bioguide": r["m"]["bioguide"], "name": r["m"]["name"],
                      "party": r["m"]["party"], "chamber": r["m"]["chamber"], "state": r["m"]["state"],
                      "parties": parties, "offices": sorted({x["m"]["bioguide"] for x in rows}), "copies": len(rows)})
    stats["units"] = len(units)
    return units, stats


def even_office_draw(pool, n, used, tag, want=None, cap=None):
    """Round-robin over offices in hash order: each office gives its first unit before any gives a second.
    `cap` is the most any one office may give this cell. `want` is a test a unit must pass; it is applied lazily, in draw order, so the result doesn't depend on speed."""
    by = collections.defaultdict(list)
    for u in pool: by[u["bioguide"]].append(u)
    order = sorted(by, key=lambda b: (used[b], rank(tag, b)))
    queue = {}
    out, rounds = [], 0
    while len(out) < n and order and (cap is None or rounds < cap):
        rounds += 1
        for b in list(order):
            if b not in queue: queue[b] = iter(sorted(by[b], key=lambda u: rank(tag, u["unit"])))
            u = next((u for u in queue[b] if want is None or want(u)), None)
            if u is None: order.remove(b); continue
            out.append(u); used[b] += 1
            if len(out) == n: break
    return out


def main():
    skip = set()
    if "--skip" in sys.argv:
        i = sys.argv.index("--skip"); skip = {r["unit"] for f in sys.argv[i + 1:] for r in common.read_jsonl(f)}; del sys.argv[i:]
    norm, out, mode = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    units, stats = load_units(norm)
    single = [u for u in units if len(u["parties"]) == 1 and u["party"] in "DR" and u["unit"] not in skip]
    stats["left_out_as_already_read"] = len(skip)
    stats["cross_party_units"] = sum(len(u["parties"]) > 1 for u in units)
    stats["independent_units"] = sum(u["parties"] == ["I"] for u in units)
    period = (lambda u: u["date"][:4]) if mode == "pilot" else (lambda u: f"{u['date'][:4]}H{1 + (int(u['date'][5:7]) > 6)}")
    cells = collections.defaultdict(list)
    for u in single: cells[(u["party"], u["chamber"], period(u))].append(u)
    used, picked, sample = collections.Counter(), set(), []
    n = int(sys.argv[4]) if len(sys.argv) > 4 else (10 if mode == "pilot" else 640)

    def take(rows, part, key):
        pool = cells.get(key, [])
        load = collections.Counter(x["bioguide"] for x in pool)
        for u in rows:
            picked.add(u["unit"])
            sample.append({k: v for k, v in u.items()} | {"part": part, "cell": "|".join(key) if isinstance(key, tuple) else key,
                          "cell_units": len(pool), "cell_offices": len(load), "office_units": load.get(u["bioguide"])})
    for key in sorted(cells): take(even_office_draw(cells[key], n, used, "random", cap=None if mode == "pilot" else OFFICE_CAP), "random", key)
    if mode == "pilot":
        for q, rx in HINTS.items():
            for party in "DR":
                got = []
                for ch, k in (("house", 2), ("senate", 1)):
                    pool = [u for u in single if u["party"] == party and u["chamber"] == ch and u["unit"] not in picked]
                    got += even_office_draw(pool, k, used, "hint-" + q,
                                            lambda u: rx.search(u["title"] + "\n" + u["text"][:common.MAX_CHARS]))
                take(got, "topic:" + q, (party, "enriched", q))
    sample.sort(key=lambda u: rank("order", u["unit"]))
    out.mkdir(parents=True, exist_ok=True)
    for i, u in enumerate(sample): u["n"] = f"s{i:05d}"
    common.write_jsonl(out / "sample.jsonl", sample)
    man = {"mode": mode, "seed": SEED, "window": [START, END], "rules_version": common.VERSION, "rules_sha256": common.rules_sha(),
           "source_revision": os.environ.get("SOURCE_REVISION"), "size": len(sample), "frame": dict(stats),
           "cells": {"|".join(k): [len(v), len({u['bioguide'] for u in v})] for k, v in sorted(cells.items())},
           "seal_sha256": common.sha("\n".join(sorted(u["unit"] for u in sample)))}
    (out / "MANIFEST.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in man.items() if k != "cells"}, indent=1))


if __name__ == "__main__":
    main()
