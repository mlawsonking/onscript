"""Audit B: list every number printed in the essays (JSON text fields and figure SVG text).

The essays come from essay_source.py, which asks the one gated reader (site.load_essays).
This module does not open the essays tree.

Deterministic. Each token gets a stable id: <essay>|<field>|<n>, n counting numeric tokens
within that field in document order. Every token is given a kind:
  citation-date  receipts[].date fields (when a cited source was published; not a figure)
  date           ISO dates, years 1990..2035, "Month D" day numbers, dates inside paths
  ordinal        117th, 120th, 1st ...
  figure         everything else: counts, rates, ratios, shares, thresholds, durations
URL fields (receipts[].url, figures[].src, figures[].link) are skipped, as are hex hashes and
digits glued to identifiers (S1.9, L307, docs/13). Spelled-out cardinals from "two" upward are
listed with kind "spelled" (not recomputed individually; see the inventory notes).

Run: C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/extract_numbers.py
Writes docs/audit-2026-12-22/b/numbers.json
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import essay_source  # noqa: E402
OUT = REPO / "docs" / "audit-2026-12-22" / "b" / "numbers.json"

HEX = re.compile(r"\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{7,64}\b")
TOKEN = re.compile(
    r"(?<![\w.+\u2032])(\d{4}-\d{2}-\d{2})(?!\w)"          # ISO date, also inside a path
    r"|(?<![\w./+\u2032])"                                  # else not glued to an identifier
    r"((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:st|nd|rd|th)?%?)"
    r"(?=[x\u00d7]?(?![\w\u2032]))"                         # 2,000x keeps 2,000
)
MONTHS = ("January February March April May June July August September October November "
          "December Jan Feb Mar Apr Jun Jul Aug Sep Sept Oct Nov Dec").split()
MONTH_DAY = re.compile(r"(?:%s)\s+$" % "|".join(MONTHS))
SPELLED = re.compile(
    r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|"
    r"sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
    r"hundred|thousand|million|billion)\b", re.I)
SKIP_FIELDS = re.compile(r"(receipts\[\d+\]\.url|figures\[\d+\]\.(src|link))$")


def kind_of(field: str, tok: str, before: str) -> str:
    if re.fullmatch(r"receipts\[\d+\]\.date", field):
        return "citation-date"
    t = tok.lstrip("-")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t):
        return "date"
    if re.fullmatch(r"\d+(st|nd|rd|th)", t):
        return "ordinal"
    if re.fullmatch(r"(199\d|20[0-3]\d)", t):
        return "date"
    if MONTH_DAY.search(before[-12:]) and re.fullmatch(r"\d{1,2}", t):
        return "date"
    return "figure"


def scan(essay: str, field: str, text: str, out: list) -> None:
    if SKIP_FIELDS.search(field):
        return
    masked = HEX.sub(lambda m: "#" * len(m.group(0)), text)
    n = 0
    for m in TOKEN.finditer(masked):
        tok = m.group(1) or m.group(2)
        start = m.start(1) if m.group(1) else m.start(2)
        chunk = re.search(r"\S*$", masked[:start]).group(0)
        if m.group(2) and "/" in chunk and chunk.endswith("-"):
            continue  # a digit run inside a path or file name, not a number
        # A minus sign directly before the token, not preceded by a digit or letter, is part
        # of the number (-0.041); a hyphen after a digit is a range (2013-2020).
        if start >= 1 and masked[start - 1] in "-\u2212" and (
                start < 2 or not masked[start - 2].isalnum()):
            tok = "-" + tok
        n += 1
        a, b = max(0, start - 90), min(len(text), m.end() + 90)
        out.append({
            "id": f"{essay}|{field}|{n}",
            "essay": essay, "field": field, "n": n, "token": tok,
            "kind": kind_of(field, tok, text[:start]),
            "context": text[a:b].replace("\n", " "),
        })
    for m in SPELLED.finditer(text):
        n += 1
        a, b = max(0, m.start() - 60), min(len(text), m.end() + 60)
        out.append({"id": f"{essay}|{field}|s{n}", "essay": essay, "field": field, "n": n,
                    "token": m.group(1), "kind": "spelled",
                    "context": text[a:b].replace("\n", " ")})


def walk(essay: str, obj, path: str, out: list) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            walk(essay, v, f"{path}.{k}" if path else k, out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            walk(essay, v, f"{path}[{i}]", out)
    elif isinstance(obj, str):
        scan(essay, path, obj, out)


def svg_texts(p: Path) -> list[str]:
    s = p.read_text(encoding="utf-8")
    texts = re.findall(r"<text\b[^>]*>(.*?)</text>", s, flags=re.S)
    return [html.unescape(re.sub(r"<[^>]+>", "", t)).strip() for t in texts]


def build() -> list[dict]:
    out: list[dict] = []
    for slug, essay in essay_source.essays():
        walk(slug, essay, "", out)
    for p in sorted(essay_source.figures_dir().glob("*.svg")):
        for i, t in enumerate(svg_texts(p)):
            scan(f"svg:{p.stem}", f"text[{i}]", t, out)
    return out


def main() -> None:
    out = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    from collections import Counter
    c = Counter((r["essay"], r["kind"]) for r in out)
    for k in sorted(c):
        print(k, c[k])
    print("total", len(out))


if __name__ == "__main__":
    sys.exit(main())
