"""Audit B: recompute what can be recomputed of content/essays/graveyard-2026.json.

Independent of pipeline/ and scripts/. Most shelf numbers are verdict statistics over the
phrase shards, the leadership-title table, the margin-of-victory table and the on-script index
(S1.12, S3.7, S1.1, S1.3, S1.8, HX.5, S4.2). Those inputs were lost on 2026-11-30 or are defined
only in code; run_all.py marks them. Recomputed here from the monthly files:

S1.10a (the autumn reframe), from its registration data/reference/search/s1_10a-registration.json
  phrases    the seven registered forms, case-insensitive substring of the statement text
  population D or R member; primary also requires a bioguide and 20+ words, as the S4.4 essay
             describes the harness statement filter; ALT drops the 20+ word filter
  seasons    Q1 y-02-07..y-05-07, Q2 y-05-08..y-08-05, Q3 y-08-06..y-11-03, Q4 y-11-05..y+1-02-02
  lanes      a season counts only if wholly inside one lane (legacy within 2013-01-03..2020-12-31,
             scraper on or after 2021-01-04), counting that lane's records only
  year       valid when all four seasons are in one lane and each has >= 200 statements;
             supports H1 when Q2-Q3 > 0.01, Q1-Q3 > 0.01 and mean(Q2,Q4)-Q3 > 0.01
  snapshot   records collected by 2026-11-13 (the registration date; C1 ran right after it)
S3.7 note: Senate offices with legacy-lane releases, 2013-2016.

Run: C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/essay_graveyard_2026.py [--json OUT]
About 3 minutes.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
REG = REPO / "data" / "reference" / "search" / "s1_10a-registration.json"
CUTOFF = "2026-11-13T23:59:59"
OUT: dict[str, object] = {}


def put(key, value, note=""):
    OUT[key] = {"value": value, "note": note}
    print(f"{key}\t{value}\t{note}")


def season_of(d):
    """Return (year y, season) for a date under the registered windows, or None (the gap days)."""
    y, md = int(d[:4]), d[5:]
    if "02-07" <= md <= "05-07":
        return y, "Q1"
    if "05-08" <= md <= "08-05":
        return y, "Q2"
    if "08-06" <= md <= "11-03":
        return y, "Q3"
    if md >= "11-05":
        return y, "Q4"
    if md <= "02-02":
        return y - 1, "Q4"
    return None


def season_bounds(y, q):
    return {"Q1": (f"{y}-02-07", f"{y}-05-07"), "Q2": (f"{y}-05-08", f"{y}-08-05"),
            "Q3": (f"{y}-08-06", f"{y}-11-03"), "Q4": (f"{y}-11-05", f"{y + 1}-02-02")}[q]


def season_lane(y, q):
    a, b = season_bounds(y, q)
    if a >= "2013-01-03" and b <= "2020-12-31":
        return "legacy"
    if a >= "2021-01-04":
        return "scraper"
    return None


def main(argv):
    reg = json.loads(REG.read_text(encoding="utf-8"))
    put("reg.sha256", hashlib.sha256(REG.read_bytes()).hexdigest())
    phrases = [p.lower() for p in reg["unit_and_metric"]["phrases"]]
    n = Counter()
    hit = Counter()
    senators = set()
    for r in corpus.records("2013-01", "2026-02", cutoff=CUTOFF):
        d = (r.get("date") or "")[:10]
        if not d:
            continue
        ln = corpus.lane(r)
        if ln == "legacy" and "2013-01-01" <= d <= "2016-12-31" and corpus.chamber(r) == "Senate" \
                and corpus.bioguide(r):
            senators.add(corpus.bioguide(r))
        p = corpus.party_letter(r)
        if p not in ("D", "R"):
            continue
        so = season_of(d)
        if so is None or not (2013 <= so[0] <= 2025):
            continue
        y, q = so
        if season_lane(y, q) != ln:
            continue
        t = corpus.text_lower(r)
        h = any(ph in t for ph in phrases)
        wordy = bool(corpus.bioguide(r)) and len(corpus.WORD_RE.findall(t)) >= 20
        for v, ok in (("main", wordy), ("ALT_all", True)):
            if ok:
                n[(v, y, q)] += 1
                hit[(v, y, q)] += 1 if h else 0
    put("s37.senate_offices_legacy_2013_2016", len(senators))
    for v in ("main", "ALT_all"):
        lab = "" if v == "main" else "ALT_all."
        valid = k = ks = kp = ks0 = kp0 = 0
        for y in range(2013, 2026):
            qs = ("Q1", "Q2", "Q3", "Q4")
            if any(season_lane(y, q) is None for q in qs) or len({season_lane(y, q) for q in qs}) > 1:
                continue
            if any(n[(v, y, q)] < 200 for q in qs):
                continue
            valid += 1
            s = {q: hit[(v, y, q)] / n[(v, y, q)] for q in qs}
            ds, dp, t = s["Q2"] - s["Q3"], s["Q1"] - s["Q3"], (s["Q2"] + s["Q4"]) / 2 - s["Q3"]
            ks += ds > 0.01
            kp += dp > 0.01
            ks0 += ds > 0
            kp0 += dp > 0
            k += (ds > 0.01 and dp > 0.01 and t > 0.01)
            put(f"{lab}s110a.{y}", f"Q1={s['Q1']:.4f} Q2={s['Q2']:.4f} Q3={s['Q3']:.4f} Q4={s['Q4']:.4f}")
        put(f"{lab}s110a.valid_years", valid)
        put(f"{lab}s110a.years_support", k)
        put(f"{lab}s110a.autumn_below_summer", ks, "Q2 - Q3 > 0.01")
        put(f"{lab}s110a.autumn_below_spring", kp, "Q1 - Q3 > 0.01")
        put(f"{lab}s110a.ALT_strict.autumn_below_summer", ks0, "Q2 - Q3 > 0")
        put(f"{lab}s110a.ALT_strict.autumn_below_spring", kp0, "Q1 - Q3 > 0")

    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps(OUT, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
