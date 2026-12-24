"""Audit B: the one command that reproduces the essay-figure table.

  C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/run_all.py

1. Rebuilds the number inventory (extract_numbers.py -> docs/audit-2026-12-22/b/numbers.json).
2. Runs the seven per-essay recompute scripts (four at a time, about 10 minutes in all) and keeps
   their outputs in docs/audit-2026-12-22/b/recomputed/<script>.json.
   --reuse skips step 2 and classifies against the outputs already on disk.
3. Puts every token in one bucket (figure_map.py explains the order) and compares each mapped
   figure with its recomputed value.
4. Writes docs/audit-2026-12-22/b/results.json and RESULTS.md and prints the counts.
Exit status 1 if any token is unclassified.

Imports nothing from pipeline/ or scripts/ outside scripts/audit_b, with one exception:
essay_source.py asks site.load_essays for the essay text, because the essay gate allows one
reader of the essays tree. No recompute logic is shared. Needs the monthly files
under ONSCRIPT_DATA_ROOT (default H:/onscript-data). Needs no privacy salt: nothing here reads
member names beyond counting bioguide ids, and no output carries a name.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import essay_source  # noqa: E402
import extract_numbers  # noqa: E402
import figure_map  # noqa: E402

OUTDIR = REPO / "docs" / "audit-2026-12-22" / "b"
RECOMP = OUTDIR / "recomputed"
SCRIPTS = {
    "friday": "essay_friday_night_dump.py",
    "president": "essay_president_naming.py",
    "seam": "essay_provenance_seam.py",
    "great": "essay_great_intensification.py",
    "self": "essay_self_audit.py",
    "graveyard": "essay_graveyard_2026.py",
    "retro": "essay_retrospective_2026.py",
}
ESSAY_OF_SVG = {
    "svg:friday-dump-ratios": "friday-night-dump", "svg:great-intensification-lanes": "great-intensification",
    "svg:p7-daily-statements": "retrospective-2026", "svg:p8-seam-lanes": "provenance-seam",
    "svg:p8-verdict-table": "provenance-seam", "svg:race-2026-w23": "self-audit",
    "svg:s19-weekly-overlap": "self-audit", "svg:s29-president-naming": "president-naming",
}


def run_scripts():
    RECOMP.mkdir(parents=True, exist_ok=True)

    def one(item):
        short, fn = item
        out = RECOMP / f"{short}.json"
        log = RECOMP / f"{short}.log"
        with log.open("w", encoding="utf-8") as fh:
            rc = subprocess.call([sys.executable, "-I", str(HERE / fn), "--json", str(out)],
                                 stdout=fh, stderr=subprocess.STDOUT)
        return short, rc

    with ThreadPoolExecutor(max_workers=4) as ex:
        for short, rc in ex.map(one, SCRIPTS.items()):
            print(f"ran {SCRIPTS[short]}: exit {rc}")
            if rc:
                raise SystemExit(f"{SCRIPTS[short]} failed; see {RECOMP / (short + '.log')}")


def load_values():
    vals = {}
    for short in SCRIPTS:
        p = RECOMP / f"{short}.json"
        vals[short] = {k: v["value"] for k, v in json.loads(p.read_text(encoding="utf-8")).items()}
    fr = vals["friday"]
    fr["max_party_ratio"] = max(fr[f"{h}.core.party_{p}.ratio"] for h in "AB" for p in "DR")
    gy = vals["graveyard"]
    gy["s110a.need"] = math.ceil(0.9 * gy["s110a.valid_years"])
    return vals


def parse_printed(tok):
    t = tok.replace(",", "").rstrip("%")
    t = re.sub(r"(st|nd|rd|th)$", "", t)
    return Decimal(t)


def compare(tok, value, opt):
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return value == tok, "exact date"
    if value is None:
        return False, "no value"
    printed = parse_printed(tok)
    v = Decimal(str(value))
    if "tol" in opt:
        return abs(v - printed) <= Decimal(str(opt["tol"])), f"tolerance +/-{opt['tol']}"
    if opt.get("approx") or opt.get("rate"):
        return abs(v - printed) <= Decimal("0.5"), "'about': rounds to the printed integer"
    exp = printed.as_tuple().exponent
    if exp >= 0:
        return v == printed, "exact count"
    half = Decimal(1).scaleb(exp) / 2
    return abs(v - printed) <= half + Decimal("1e-9"), f"rounds to {-exp} decimals"


AXIS = re.compile(r"^-?[\d,]+(\.\d+)?[x%]?$")


def classify(tokens, vals):
    rows = []
    cant = [(e, re.compile(rx), why) for e, rx, why in figure_map.CANT]
    for t in tokens:
        tid = t["id"]
        row = {k: t[k] for k in ("id", "essay", "field", "n", "token", "kind", "context")}
        if tid in figure_map.FIG:
            script, key, opt = figure_map.FIG[tid]
            keys = key if isinstance(key, list) else [key]
            try:
                value = sum(vals[script][k] for k in keys) if len(keys) > 1 else vals[script][keys[0]]
            except KeyError as exc:
                row.update(status="UNCLASSIFIED", reason=f"missing key {exc}")
                rows.append(row)
                continue
            ok, rule = compare(t["token"], value, opt)
            row.update(status="matches" if ok else "differs", recomputed=value,
                       key=f"{script}:{'+'.join(keys)}", rule=rule,
                       basis=opt.get("basis", "monthly-files"))
        elif tid in figure_map.NONFIG:
            row.update(status="not-a-figure", reason=figure_map.NONFIG[tid])
        elif t["kind"] != "figure":
            row.update(status="not-a-figure", reason=f"extractor kind: {t['kind']}")
        elif t["essay"].startswith("svg:") and AXIS.match(t["context"].strip()):
            row.update(status="not-a-figure", reason="axis tick label")
        else:
            why = figure_map.CANT_ID.get(tid) or next(
                (w for e, rx, w in cant if e == t["essay"] and rx.match(t["field"])), None)
            if why is None or why == "UNMAPPED":
                row.update(status="UNCLASSIFIED", reason="no rule")
            else:
                row.update(status="cannot-recompute", reason=why)
        rows.append(row)
    return rows


def stated_sources():
    """The provenance block each essay prints: the source, registration and rerun it cites."""
    out = {}
    for slug, essay in essay_source.essays():
        prov = essay.get("provenance") or {}
        out[slug] = {k: v for k, v in prov.items() if isinstance(v, str)}
    return out


def write_inventory(rows, prov):
    L = [f"# Audit B inventory: every number in {essay_source.tree_label()} and its stated source", "",
         "Generated by `C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/run_all.py` "
         "(machine-readable: `numbers.json`, with status: `results.json`).", "",
         "Each essay cites its sources in one provenance block; the figure rows below point to it.",
         ""]
    for e, p in prov.items():
        L += [f"## Stated sources: {e}", ""] + [f"- **{k}**: {v}" for k, v in p.items()] + [""]
    L += ["## All numbers", "", "| id | essay | location | number | kind | status | context |",
          "|---|---|---|---|---|---|---|"]
    for r in rows:
        ctx = r["context"].replace("|", "/").replace("\n", " ")
        L.append(f"| {r['id']} | {ESSAY_OF_SVG.get(r['essay'], r['essay'])} | {r['field']} | "
                 f"{r['token']} | {r['kind']} | {r['status']} | {ctx} |")
    (OUTDIR / "INVENTORY.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def write(rows):
    prov = stated_sources()
    tree = essay_source.tree_label()
    for r in rows:
        r["stated_source"] = f"provenance block of {tree}/{ESSAY_OF_SVG.get(r['essay'], r['essay'])}.json"
    write_inventory(rows, prov)
    (OUTDIR / "stated_sources.json").write_text(json.dumps(prov, indent=1, ensure_ascii=False) + "\n",
                                                encoding="utf-8")
    (OUTDIR / "results.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n",
                                         encoding="utf-8")
    from collections import Counter
    c = Counter(r["status"] for r in rows)
    per = Counter((ESSAY_OF_SVG.get(r["essay"], r["essay"]), r["status"]) for r in rows)
    essays = sorted({ESSAY_OF_SVG.get(r["essay"], r["essay"]) for r in rows})
    L = [f"# Audit B results: every number in {essay_source.tree_label()}", "",
         "Generated by `C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/run_all.py`.",
         "Do not edit by hand. Statuses: matches / differs / cannot-recompute for figures;",
         "not-a-figure for units, parameters, labels, dates and citation dates.", "",
         "| Essay (with its figures) | matches | differs | cannot-recompute | not-a-figure |",
         "|---|---|---|---|---|"]
    for e in essays:
        L.append(f"| {e} | {per[(e, 'matches')]} | {per[(e, 'differs')]} | "
                 f"{per[(e, 'cannot-recompute')]} | {per[(e, 'not-a-figure')]} |")
    L.append(f"| **all** | {c['matches']} | {c['differs']} | {c['cannot-recompute']} | "
             f"{c['not-a-figure']} |")
    L += ["", "## Figures that differ", "",
          "| id | printed | recomputed | rule | key | context |", "|---|---|---|---|---|---|"]
    for r in rows:
        if r["status"] == "differs":
            L.append(f"| {r['id']} | {r['token']} | {r['recomputed']} | {r['rule']} | {r['key']} | "
                     f"{r['context'][60:150].replace('|', '/')} |")
    L += ["", "## Figures that match", "", "| id | printed | recomputed | rule | basis | key |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        if r["status"] == "matches":
            L.append(f"| {r['id']} | {r['token']} | {r['recomputed']} | {r['rule']} | {r['basis']} | "
                     f"{r['key']} |")
    L += ["", "## Figures that cannot be recomputed", "", "| id | printed | reason |", "|---|---|---|"]
    for r in rows:
        if r["status"] == "cannot-recompute":
            L.append(f"| {r['id']} | {r['token']} | {r['reason']} |")
    L += ["", "## Not a figure", "", "| id | token | reason |", "|---|---|---|"]
    for r in rows:
        if r["status"] == "not-a-figure":
            L.append(f"| {r['id']} | {r['token']} | {r['reason']} |")
    (OUTDIR / "RESULTS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return c


def main(argv):
    tokens = extract_numbers.build()
    extract_numbers.OUT.write_text(json.dumps(tokens, indent=1, ensure_ascii=False) + "\n",
                                   encoding="utf-8")
    if "--reuse" not in argv:
        run_scripts()
    rows = classify(tokens, load_values())
    c = write(rows)
    print(f"tokens {len(rows)}: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    bad = [r for r in rows if r["status"] == "UNCLASSIFIED"]
    for r in bad[:40]:
        print("UNCLASSIFIED", r["id"], r["token"], r.get("reason"), "|", r["context"][50:130])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
