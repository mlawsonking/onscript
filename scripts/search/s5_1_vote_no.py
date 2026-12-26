"""S5.1 Vote No, Take the Dough (docs/12 Wave S5; protocol docs/41).

Pairs a member's recorded No on the final passage of a law with that member's later releases that
credit the same law, or a program only that law funds, for announced money. No model runs here.
Every rule and number is read from data/reference/search/s5_1-registration.json.

  votes     fetch official roll calls, write data/reference/search/s5_1-votes.json
  dev       tuning sample from YES voters only (never prints a No voter's release)
  gate      stage 1: how many comparable No-vote pairs exist, and stop if too few
  measure   stage 2: apply the counting rule, placebo, Yes-voter benchmark
  sample    stage 3: draw the reading packet
  read      stage 3: error share, interval and adjusted rate from the labels file
Named output goes to DATA_ROOT/evidence/S5.1, never to the repository.
"""
from __future__ import annotations

import hashlib
import json
import pickle
import random
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.dataroot import DATA_ROOT  # noqa: E402

REG_PATH = ROOT / "data/reference/search/s5_1-registration.json"
VOTES_PATH = ROOT / "data/reference/search/s5_1-votes.json"
EVID = DATA_ROOT / "evidence" / "S5.1"
MIRROR = DATA_ROOT / "raw" / "congress-press"
I = re.IGNORECASE
_ABBR = re.compile(r"\b(U\.S|H\.R|H\.J|S|Rep|Reps|Sen|Sens|Dr|Mr|Mrs|Ms|St|Ste|No|Inc|Jr|Sr|Gov|Lt|Ft|Mt|Dept|Co|Corp|Ave|approx|D\.C|[A-Z])\.(?=\s)")
COMPARABLE = ("COUNTED", "OTHER_LAW", "NO_LINK", "OWN_REQUEST", "AVAILABILITY")   # announcement-shaped
UNCOUNTED = ("NO_LINK", "CRITICAL", "OTHER_LAW", "NOT_AN_ANNOUNCEMENT")
_SPLIT = re.compile(r"(?<=[.!?])[\"”’')]*\s+(?=[\"“‘(]?[A-Z0-9$])|\n+")


def sentences(text):
    """Split on sentence ends and line breaks, without breaking after an abbreviation ('U.S. Department')."""
    held = _ABBR.sub(lambda m: m[1] + "\x00", text)
    return [s.replace("\x00", ".").strip() for s in _SPLIT.split(held) if s and s.strip()]


def load_reg():
    return json.loads(REG_PATH.read_text(encoding="utf-8"))


# --- votes ---------------------------------------------------------------------------------------
def house_url(y, n):
    return f"https://clerk.house.gov/evs/{y}/roll{n:03d}.xml"


def senate_url(c, s, n):
    return f"https://www.senate.gov/legislative/LIS/roll_call_votes/vote{c}{s}/vote_{c}_{s}_{n:05d}.xml"


def _get(url, path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        path.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        time.sleep(0.2)
    return path.read_bytes()


def parse_house(xml):
    r = ET.fromstring(xml)
    out = {}
    for rv in r.iter("recorded-vote"):
        leg = rv.find("legislator")
        out[leg.get("name-id")] = (leg.get("party"), rv.findtext("vote"))
    meta = {k: r.findtext(".//" + t) for k, t in (("bill", "legis-num"), ("question", "vote-question"),
                                                  ("date", "action-date"), ("result", "vote-result"))}
    meta["yea"] = int(r.findtext(".//totals-by-vote/yea-total"))
    meta["nay"] = int(r.findtext(".//totals-by-vote/nay-total"))
    return meta, out


def parse_senate(xml, lis):
    r = ET.fromstring(xml)
    out = {}
    for m in r.iter("member"):
        b = lis.get(m.findtext("lis_member_id"))
        if not b:
            raise SystemExit(f"no bioguide for LIS id {m.findtext('lis_member_id')} {m.findtext('member_full')}")
        out[b] = (m.findtext("party"), m.findtext("vote_cast"))
    meta = {"bill": r.findtext("document/document_name"), "question": r.findtext("vote_question_text"),
            "date": r.findtext("vote_date"), "result": r.findtext("vote_result"),
            "yea": int(r.findtext("count/yeas")), "nay": int(r.findtext("count/nays"))}
    return meta, out


def lis_crosswalk():
    x = {}
    for f in ("current", "historical"):
        b = _get(f"https://unitedstates.github.io/congress-legislators/legislators-{f}.json",
                 EVID / f"legislators-{f}.json")
        for m in json.loads(b):
            if m["id"].get("lis"):
                x[m["id"]["lis"]] = m["id"]["bioguide"]
    return x


def side(v):
    return {"Yea": "yes", "Aye": "yes", "Yes": "yes", "Nay": "no", "No": "no"}.get(v)


def cmd_votes():
    lis, laws = lis_crosswalk(), {}
    for L in load_reg()["laws"]:
        rec = {"public_law": L["public_law"], "rolls": [], "members": {}}
        chambers = []
        rolls = [parse_house(_get(house_url(y, n), EVID / f"votes/house-{y}-{n:03d}.xml")) + (house_url(y, n),)
                 for y, n in L["votes"]["house"]]
        chambers.append(rolls)
        c, s, n = L["votes"]["senate"]
        chambers.append([parse_senate(_get(senate_url(c, s, n), EVID / f"votes/senate-{c}-{s}-{n:05d}.xml"), lis)
                         + (senate_url(c, s, n).replace(".xml", ".htm"),)])
        nays = 0
        for rolls in chambers:
            for meta, votes, url in rolls:
                tally = Counter(side(v) for _, v in votes.values())
                if (tally["yes"], tally["no"]) != (meta["yea"], meta["nay"]):
                    raise SystemExit(f"tally mismatch {url} {tally} {meta}")
                rec["rolls"].append({**meta, "url": url})
            nays += max(m["nay"] for m, _, _ in rolls)
            for b in set().union(*(v for _, v, _ in rolls)):
                sides = {side(v[b][1]) if b in v else None for _, v, _ in rolls}
                # a law split into two votes: No only if No on every part, Yes only if Yes on every part
                if sides in ({"no"}, {"yes"}):
                    rec["members"][b] = [next(v[b][0] for _, v, _ in rolls if b in v), sides.pop()]
        if nays < 20:
            raise SystemExit(f"{L['public_law']} has {nays} Nays, below the law rule")
        laws[L["public_law"]] = rec
        print(L["public_law"], [(r["question"][:60], r["yea"], r["nay"]) for r in rec["rolls"]])
    VOTES_PATH.write_text(json.dumps({"source": "House Clerk and Senate roll-call XML; Senate LIS ids mapped to "
                                                "bioguide ids with unitedstates/congress-legislators (CC0)",
                                      "fetched": date.today().isoformat(), "laws": laws}, separators=(",", ":"),
                                     ensure_ascii=False) + "\n", encoding="utf-8")


# --- the matcher ---------------------------------------------------------------------------------
class Matcher:
    def __init__(self, reg):
        self.reg = reg
        self.rx = {k: re.compile(v, I) for k, v in reg["rules"].items() if k != "critical_scope"}
        self.alias = {L["public_law"]: re.compile("|".join(L["aliases"]), I) for L in reg["laws"]}
        self.prog = {L["public_law"]: [(n, re.compile(p, I)) for n, p in L["programs"]] for L in reg["laws"]}
        self.funders = defaultdict(list)          # program -> every listed law that funds it
        for L in reg["laws"]:
            for n, _ in L["programs"]:
                self.funders[n].append(L["public_law"])
        self.any = re.compile("|".join(x for L in reg["laws"] for x in L["aliases"] + [p for _, p in L["programs"]]), I)
        self.lead = reg["parameters"]["lead_sentences_chars"]

    def laws_in(self, s):
        return {pl for pl, rx in self.alias.items() if rx.search(s)}

    def classify(self, title, text, pl, sides):
        """`sides` maps public law -> 'yes'/'no' for this member. Returns None when the release does not
        name the law or one of its programs, else a dict with `mark` ('COUNTED' or the reason it is not)."""
        rx, title, text = self.rx, title or "", text or ""
        # text can repeat the title or arrive as one line; sentences are the unit either way
        sents = [title] + sentences(text)
        hits = []
        for i, s in enumerate(sents):
            named = bool(self.alias[pl].search(s))
            progs = [n for n, p in self.prog[pl] if p.search(s)]
            if named or progs:
                hits.append((i, s, named, progs))
        if not hits:
            return None
        body = title + "\n" + text
        out = {"hits": [h[1][:600] for h in hits[:4]], "named": any(h[2] for h in hits),
               "programs": sorted({p for h in hits for p in h[3]}),
               "disclosed_no": bool(rx["disclosed_no"].search(body)),
               "critical_elsewhere": bool(rx["critical"].search(body)),
               "self_credit": bool(rx["self_credit"].search(body))}

        def done(mark, link=None):
            return {**out, "mark": mark, "comparable": mark in COMPARABLE, "link": link and link[:600]}
        if not rx["money"].search(body):
            return done("NO_MONEY")
        if rx["title_exclude"].search(title):
            return done("NOT_AN_ANNOUNCEMENT")
        lead = title + ". " + text[: self.lead]
        if not (rx["announce_verb"].search(lead) and rx["money"].search(lead)):
            return done("NOT_AN_ANNOUNCEMENT")
        if not (rx["specific_money"].search(lead)
                or (rx["announce_verb"].search(title) and rx["title_award"].search(title))):
            return done("NOT_AN_ANNOUNCEMENT")
        reasons = []
        for i, s, named, progs in hits:
            if not (rx["money"].search(s) and rx["source_cue"].search(s)) or rx["not_award"].search(s):
                reasons.append("NO_LINK"); continue
            if rx["critical"].search(s):
                reasons.append("CRITICAL"); continue
            others = self.laws_in(s) - {pl}
            if not named:                          # program evidence: every law funding it must be a No
                for n in progs:
                    others |= set(self.funders[n]) - {pl}
            if rx["other_source"].search(s) or any(sides.get(o) != "no" for o in others):
                reasons.append("OTHER_LAW"); continue
            if rx["own_request"].search(body):
                return done("OWN_REQUEST", s)
            if rx["availability"].search(body):
                return done("AVAILABILITY", s)
            return done("COUNTED", s)
        for r in ("OTHER_LAW", "CRITICAL", "NO_LINK"):
            if r in reasons:
                return done(r)


# --- corpus --------------------------------------------------------------------------------------
def _read_month(f):
    with open(f, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            m, d = r.get("member") or {}, (r.get("date") or "")[:10]
            if len(d) == 10 and m.get("bioguide_id"):
                yield {"url": r.get("url"), "title": r.get("title") or "", "text": r.get("text") or "", "date": d,
                       "src": r.get("date_source"), "bio": m["bioguide_id"], "name": m.get("name"),
                       "state": m.get("state")}


def _scan_month(f):
    """(every release without its text, the releases that name any listed law or program with text)."""
    anyrx = re.compile(Matcher(load_reg()).any.pattern)     # patterns are lowercase; the text is lowered
    index, named = [], []
    for r in _read_month(f):
        if anyrx.search((r["title"] + "\n" + r["text"]).lower()):
            named.append(r)
        index.append((r["bio"], r["url"], r["title"] if not r["url"] else "", r["date"], r["src"]))
    return index, named


_CORPUS = None


def corpus():
    """The archive, one process per month file, cached per registration file."""
    global _CORPUS
    if _CORPUS is None:
        key = hashlib.sha256(Matcher(load_reg()).any.pattern.encode()).hexdigest()[:16]   # names only
        cache = EVID / f"corpus-{key}.pickle"
        if not cache.exists():
            files = [f for f in sorted(MIRROR.glob("*.jsonl")) if f.stem >= "2012-01"]
            index, named = [], []
            with ProcessPoolExecutor(12) as ex:
                for i, n in ex.map(_scan_month, files):
                    index += i
                    named += n
            cache.write_bytes(pickle.dumps((index, named)))
        _CORPUS = pickle.loads(cache.read_bytes())       # our own file, written above
    return _CORPUS


def build_rows(reg, votes, want_side):
    """Every (member, law, release) row where the release names the law, for members on `want_side`,
    from `placebo_days` before enactment on. Also the exposure: releases after enactment by source."""
    M = Matcher(reg)
    placebo = timedelta(days=reg["parameters"]["placebo_days"])
    enacted = {L["public_law"]: L["enacted"] for L in reg["laws"]}
    start = {pl: (date.fromisoformat(d) - placebo).isoformat() for pl, d in enacted.items()}
    first_year = {pl: (date.fromisoformat(d) + placebo).isoformat() for pl, d in enacted.items()}
    sides = defaultdict(dict)
    for pl, v in votes["laws"].items():
        for b, (_, s) in v["members"].items():
            sides[b][pl] = s
    index, named = corpus()
    exposure, rows, seen = defaultdict(Counter), [], set()
    for bio, url, title, day, src in index:
        mine, key = sides.get(bio), (bio, url or (title, day))
        if not mine or key in seen:
            continue
        seen.add(key)
        for pl, s in mine.items():
            if s != want_side:
                continue
            if day > enacted[pl]:
                exposure[(bio, pl)][src] += 1
                if day <= first_year[pl]:
                    exposure[(bio, pl)][f"{src}:y1"] += 1
            elif day >= start[pl]:
                exposure[(bio, pl)][f"{src}:pre"] += 1
    seen = set()
    for r in named:
        mine, key = sides.get(r["bio"]), (r["bio"], r["url"] or (r["title"], r["date"]))
        if not mine or key in seen:
            continue
        seen.add(key)
        laws = [pl for pl, s in mine.items() if s == want_side]
        for pl in laws:
            if r["date"] < start[pl] or r["date"] == enacted[pl]:
                continue
            c = M.classify(r["title"], r["text"], pl, mine)
            if c:
                rows.append({"law": pl, "party": votes["laws"][pl]["members"][r["bio"]][0], "bio": r["bio"],
                             "name": r["name"], "state": r["state"], "date": r["date"], "src": r["src"],
                             "period": "pre" if r["date"] < enacted[pl] else "post",
                             "y1": enacted[pl] < r["date"] <= first_year[pl], "url": r["url"], "title": r["title"], **c})
    return rows, exposure


def scope_of(reg):
    p = reg["parameters"]
    primary = {L["public_law"] for L in reg["laws"] if L["enacted"] >= p["primary_enacted_from"]}
    return {"primary": (primary, lambda s: s == p["primary_date_source"]),
            "older_laws_legacy": ({L["public_law"] for L in reg["laws"]} - primary, lambda s: s == "legacy")}


def flagged(r):
    return r["disclosed_no"] or r["critical_elsewhere"] or r["self_credit"]


def rates(reg, votes, rows, exposure, want_side, mark="COUNTED"):
    full_to = reg["parameters"]["full_year_enacted_to"]
    full = {L["public_law"] for L in reg["laws"] if L["enacted"] <= full_to}
    out = {}
    for scope, (laws, src_ok) in scope_of(reg).items():
        res = {}
        for party in ("D", "R"):
            cast = {(b, pl) for pl in laws for b, (p, s) in votes["laws"][pl]["members"].items()
                    if p == party and s == want_side}
            seen_ = {k for k in cast if any(n for s, n in exposure[k].items() if src_ok(s))}
            post = [r for r in rows if r["period"] == "post" and r["law"] in laws and r["party"] == party and src_ok(r["src"])]
            named = {(r["bio"], r["law"]) for r in post}
            comp = {(r["bio"], r["law"]) for r in post if r["comparable"]}
            cnt = {(r["bio"], r["law"]) for r in post if r["mark"] == mark}
            y1_seen = {k for k in cast if k[1] in full and any(n for s, n in exposure[k].items() if s and s.endswith(":y1") and src_ok(s[:-3]))}
            y1_cnt = {(r["bio"], r["law"]) for r in post if r["mark"] == mark and r["y1"] and r["law"] in full}
            clean = {(r["bio"], r["law"]) for r in post if r["mark"] == mark and not flagged(r)}
            res[party] = {"first_year": {"denominator": len(y1_seen), "counted": len(y1_cnt),
                                         "rate": len(y1_cnt) / len(y1_seen) if y1_seen else None},
                          "counted_pairs_no_flag": len(clean), "vote_pairs": len(cast), "vote_pairs_with_later_release": len(seen_),
                          "members": len({b for b, _ in cast}), "members_with_later_release": len({b for b, _ in seen_}),
                          "pairs_naming_law": len(named), "comparable_pairs": len(comp),
                          "comparable_members": len({b for b, _ in comp}),
                          "counted_pairs": len(cnt), "counted_members": len({b for b, _ in cnt}),
                          "counted_releases": sum(r["mark"] == mark for r in post),
                          "marks_releases": dict(Counter(r["mark"] for r in post)),
                          "pair_rate": len(cnt) / len(seen_) if seen_ else None,
                          "member_rate": len({b for b, _ in cnt}) / len({b for b, _ in seen_}) if seen_ else None}
        out[scope] = res
    return out


def _load():
    return load_reg(), json.loads(VOTES_PATH.read_text(encoding="utf-8"))


def _rows_cached(side_):
    p = EVID / f"rows-{side_}.jsonl"
    reg, votes = _load()
    rows, exposure = build_rows(reg, votes, side_)
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return reg, votes, rows, exposure


def cmd_dev():
    reg, _, rows, _ = _rows_cached("yes")
    rng = random.Random(reg["parameters"]["dev_seed"])
    post = [r for r in rows if r["period"] == "post"]
    print(Counter(r["mark"] for r in post))
    for p in ("D", "R"):                 # registered check on the 'critical' word list
        c = Counter(r["mark"] for r in post if r["party"] == p)
        link = sum(c[m] for m in ("COUNTED", "CRITICAL", "OTHER_LAW", "OWN_REQUEST", "AVAILABILITY"))
        print(p, dict(c), "critical share of linking releases", round(c["CRITICAL"] / link, 4) if link else None)
    pick = []
    for party in ("D", "R"):
        for grp in (lambda r: r["mark"] == "COUNTED", lambda r: r["mark"] != "COUNTED"):
            pool = sorted((r for r in post if r["party"] == party and grp(r)), key=lambda r: (r["url"] or "", r["law"]))
            pick += rng.sample(pool, min(len(pool), reg["parameters"]["dev_n"] // 4))
    (EVID / "dev-sample.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in pick), encoding="utf-8")


def cmd_gate():
    reg, votes, rows, exposure = _rows_cached("no")
    floor, r = reg["parameters"]["gate_min_members_per_party"], rates(reg, votes, rows, exposure, "no")
    keep = ("vote_pairs", "vote_pairs_with_later_release", "members", "members_with_later_release",
            "pairs_naming_law", "comparable_pairs", "comparable_members")
    for scope, v in r.items():
        for p in ("D", "R"):
            print(scope, p, {k: v[p][k] for k in keep})
    ok = {p: r["primary"][p]["comparable_members"] >= floor for p in ("D", "R")}
    print("gate", floor, ok, "PROCEED" if any(ok.values()) else "STOP")


def placebo(reg, rows):
    """The same matcher on releases from the year before enactment, when no money from the law can exist.
    Only laws whose whole year before and after sits inside the scraper source. Kept apart: releases
    naming the law, and program-only releases, which cannot exist before the law."""
    p, out = reg["parameters"], {}
    lo, hi = p["placebo_enacted"]
    laws = {L["public_law"] for L in reg["laws"] if lo <= L["enacted"] <= hi}
    src_ok = lambda s: s == p["primary_date_source"]  # noqa: E731
    for party in ("D", "R"):
        sel = [r for r in rows if r["party"] == party and r["law"] in laws and src_ok(r["src"]) and r["mark"] == "COUNTED"]
        pre = {(r["bio"], r["law"]) for r in sel if r["period"] == "pre"}
        y1 = {(r["bio"], r["law"]) for r in sel if r["y1"]}
        named = {k: len({(r["bio"], r["law"]) for r in sel if r["named"] and r[k2] == v})
                 for k, k2, v in (("pre", "period", "pre"), ("y1", "y1", True))}
        ok = len(y1) >= p["placebo_min_pairs"]
        out[party] = {"pre_pairs": len(pre), "first_year_pairs": len(y1), "named_law_only": named,
                      "ratio": len(pre) / len(y1) if y1 else None,
                      "verdict": "NOT EVALUABLE" if not ok else
                      ("ARTIFACT" if len(pre) / len(y1) >= p["placebo_max_ratio"] else "PASS")}
    return out


def cmd_measure():
    out = {}
    for side_ in ("no", "yes"):
        reg, votes, rows, exposure = _rows_cached(side_)
        out[side_] = rates(reg, votes, rows, exposure, side_)
        out[side_]["placebo"] = placebo(reg, rows)
        by_law = {}
        primary, src_ok = scope_of(reg)["primary"]
        for L in reg["laws"]:
            pl = L["public_law"]
            ok = src_ok if pl in primary else (lambda s: s == "legacy")
            cell = {}
            for p in ("D", "R"):
                cast = {b for b, (q, s) in votes["laws"][pl]["members"].items() if q == p and s == side_}
                seen_ = {b for b in cast if any(n for s, n in exposure[(b, pl)].items() if ok(s))}
                sel = [r for r in rows if r["law"] == pl and r["party"] == p and r["period"] == "post" and ok(r["src"])]
                cell[p] = {"votes": len(cast), "with_later_release": len(seen_),
                           "comparable": len({r["bio"] for r in sel if r["comparable"]}),
                           "counted": len({r["bio"] for r in sel if r["mark"] == "COUNTED"})}
            by_law[pl] = {"name": L["name"], **cell}
        out[side_]["by_law"] = by_law
    p = EVID / "measure.json"
    p.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


def lead_pairs(reg, rows):
    """One row per counted (member, law): its earliest counted release. The unit that gets read."""
    laws, src_ok = scope_of(reg)["primary"]
    best = {}
    for r in sorted(rows, key=lambda r: (r["date"], r["url"] or "")):
        if r["period"] == "post" and r["mark"] == "COUNTED" and r["law"] in laws and src_ok(r["src"]):
            best.setdefault((r["bio"], r["law"]), r)
    return best


def cmd_sample():
    reg, votes = _load()
    rows = [json.loads(x) for x in (EVID / "rows-no.jsonl").read_text(encoding="utf-8").splitlines()]
    best, n = lead_pairs(reg, rows), reg["parameters"]["read_sample_per_party"]
    rng, pick = random.Random(reg["parameters"]["read_seed"]), []
    for p in ("D", "R"):
        pool = [best[k] for k in sorted(best) if best[k]["party"] == p]
        pick += rng.sample(pool, min(n, len(pool)))
    laws, src_ok = scope_of(reg)["primary"]
    for p in ("D", "R"):                 # the other side: what the rule left out
        pool = sorted((r for r in rows if r["party"] == p and r["period"] == "post" and r["mark"] in UNCOUNTED
                       and r["law"] in laws and src_ok(r["src"]) and (r["bio"], r["law"]) not in best),
                      key=lambda r: (r["bio"], r["law"], r["date"], r["url"] or ""))
        pick += rng.sample(pool, min(reg["parameters"]["read_uncounted_per_party"], len(pool)))
    rng.shuffle(pick)
    want = {(r["bio"], r["url"]) for r in pick}
    text = {(r["bio"], r["url"]): r["text"] for r in corpus()[1] if (r["bio"], r["url"]) in want}
    with open(EVID / "read-sample.jsonl", "w", encoding="utf-8") as f:
        for i, r in enumerate(pick, 1):
            f.write(json.dumps({"n": i, **r, "rolls": [x["url"] for x in votes["laws"][r["law"]]["rolls"]],
                                "text": text[(r["bio"], r["url"])]}, ensure_ascii=False) + "\n")
    print(Counter((r["party"], r["mark"] == "COUNTED") for r in pick))


def wilson(k, n, z=1.96):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5)
    return [round(max(0, (c - h) / d), 4), round(min(1, (c + h) / d), 4)]


def cmd_read():
    """labels.json: {"<n>": {"ok": true|false, "why": "..."}}. For an uncounted row, ok means rightly left out."""
    pick = [json.loads(x) for x in (EVID / "read-sample.jsonl").read_text(encoding="utf-8").splitlines()]
    lab = json.loads((EVID / "labels.json").read_text(encoding="utf-8"))
    m = json.loads((EVID / "measure.json").read_text(encoding="utf-8"))["no"]["primary"]
    out = {}
    for p in ("D", "R"):
        for kind in ("COUNTED", "UNCOUNTED"):
            mine = [r for r in pick if r["party"] == p and (r["mark"] == "COUNTED") == (kind == "COUNTED")]
            wrong = [r["n"] for r in mine if not lab[str(r["n"])]["ok"]]
            share = len(wrong) / len(mine) if mine else None
            out[f"{p}_{kind}"] = {"read": len(mine), "wrong": len(wrong), "share": share, "wilson95": wilson(len(wrong), len(mine)),
                                  "why": dict(Counter(lab[str(n)]["why"] for n in wrong))}
            if kind == "COUNTED" and mine:
                out[f"{p}_{kind}"]["adjusted_pair_rate"] = (m[p]["pair_rate"] or 0) * (1 - share)
                out[f"{p}_{kind}"]["adjusted_first_year_rate"] = (m[p]["first_year"]["rate"] or 0) * (1 - share)
    (EVID / "read.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"votes": cmd_votes, "dev": cmd_dev, "gate": cmd_gate, "measure": cmd_measure, "sample": cmd_sample, "read": cmd_read}[sys.argv[1]]()
