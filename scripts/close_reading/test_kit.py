"""Run: python test_kit.py  (no network, no model)"""
import json, subprocess, sys, tempfile
from pathlib import Path
import check, common

MD = "=== STATEMENT 01 ===\nTITLE: A\nTEXT:\nI will vote against the new tariffs on lumber.\n\n=== STATEMENT 02 ===\nTITLE: B\nTEXT:\nHappy “Independence Day” to all of our neighbors.\n"
KEY = {"01": "s1", "02": "s2"}
row = lambda s, pos=(), **k: json.dumps({"s": s, "topic": "other", "kind": "other", "positions": list(pos), "off_list": None} | k)
P = lambda q, pos, quote, **k: {"q": q, "pos": pos, "quote": quote, "basis": "argued", "call": "clear", "why": "The author says so in plain words."} | k


def test_good_and_quote_folding():
    r, e = check.check_batch(MD, [row("01", [P("TRA1", "opposes", "vote against the new  tariffs on lumber")]), row("02")], KEY)
    assert not e and r[0]["positions"]["TRA1"]["pos"] == "opposes" and r[1]["positions"] == {}
    assert common.quote_ok('Happy "Independence Day" to all of our', MD)

def test_invented_quote_is_dropped():
    r, e = check.check_batch(MD, [row("01", [P("TRA1", "opposes", "I hate every single tariff ever")]), row("02")], KEY)
    assert not e and r[0]["positions"] == {} and r[0]["dropped_quotes"] == 1

def test_incomplete_or_illegal_batches_are_refused():
    for lines in ([row("01")], [row("01"), row("01"), row("02")], [row("01"), row("02"), row("03")], [row("01", topic="x"), row("02")],
                  [row("01", [P("ZZZ", "opposes", "a b c d e")]), row("02")], [row("01", [P("TRA1", "agrees", "a b c d e")]), row("02")], ["nope", row("01"), row("02")], [row("01", [P("TRA1", "opposes", "vote against the new tariffs", why="")]), row("02")],
                  [row("01", [P("TRA1", "opposes", "vote against the new tariffs", basis="guess")]), row("02")]):
        assert check.check_batch(MD, lines, KEY)[1], lines

def test_mask():
    t = common.mask("Rep. Tom Kean, Jr. (NJ-07) and Ann Lee (D-CA-12). KEAN: Kean’s bill. a_b@kean.house.gov", "Thomas H. Kean, Jr.")
    assert "kean" not in t.lower() and "D-CA" not in t and "Ann Lee" in t

def test_score_known_answers():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); s, r = [], []
        for i in range(40):
            n = f"s{i}"; s.append({"n": n, "party": "DR"[i % 2], "chamber": ("house", "senate")[i // 2 % 2], "part": "random"})
            for c in "AB":
                pos = {} if i % 4 == 3 else {"TRA1": {"pos": "supports" if i % 2 else "opposes", "quote": "x", "basis": "argued", "call": "clear", "why": "x"}}
                if c == "B" and i == 0: pos = {"TRA1": {"pos": "supports", "quote": "x", "basis": "argued", "call": "clear", "why": "x"}}
                r.append({"n": n, "cond": c, "positions": pos, "dropped_quotes": 0})
        common.write_jsonl(d / "r", r); common.write_jsonl(d / "s", s)
        o = json.loads(subprocess.run([sys.executable, str(common.HERE / "score.py"), str(d / "r"), str(d / "s")], capture_output=True, text=True, check=True).stdout)
        assert o["all"]["opposite_direction"] == 1 and o["all"]["found_by_both"] == 30 and o["all"]["f1"] == 1 and o["all"]["statements_differing"] == 1
        assert 0.9 < o["all"]["alpha"] < 1 and o["party_gap_D_minus_R"][0] == 5.0 and not o["pass"]["opposite_direction"]

def test_review_plants_are_scored():
    import review
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); s, r = [], []
        for i in range(60):
            n = f"s{i}"; s.append({"n": n, "party": "DR"[i % 2], "part": "topic:TRA1", "name": "Ann Lee", "title": "T", "text": "Tariffs hurt every grower in this state. We will help fund the new grant for the local roads next year."})
            pos = {} if i % 3 == 0 else {"TRA1": {"pos": "opposes", "quote": "Tariffs hurt every grower in this state", "basis": "argued", "call": "clear", "why": "It says so."}}
            r.append({"n": n, "cond": "A", "kind": "position" if pos else "announcement", "positions": pos})
        common.write_jsonl(d / "r", r); common.write_jsonl(d / "sample.jsonl", s); review.build(d / "r", d, d / "b", "A")
        (d / "a").mkdir(); key = json.loads((d / "b" / "KEY-RA.json").read_text()); kinds = set()
        for bid, k in key.items():
            kinds |= {x["plant"] for x in k.values()}
            (d / "a" / f"{bid}.jsonl").write_text("\n".join(json.dumps({"r": i, "verdict": "wrong_direction" if x["plant"] == "flipped" else "holds", "because": "It does."}) for i, x in k.items()))
        review.score(d / "b", d / "a", d, d / "o"); o = json.loads((d / "o").read_text())
        assert kinds == {None, "flipped", "wrong_question", "no_side"} and o["real_labels"] == 40 and o["refuted"] == 0 and 0 < o["planted_caught"] < o["planted"]

def test_settle_keeps_the_weaker_reading():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); L = lambda **k: {"pos": "supports", "quote": "q", "basis": "argued", "call": "clear", "why": "w"} | k
        common.write_jsonl(d / "sample.jsonl", [{"n": "s1", "unit": "u1"}, {"n": "s2", "unit": "u2"}])
        R = lambda n, c, p: {"n": n, "cond": c, "topic": "other", "positions": p, "rules_version": "v", "rules_sha256": "h"}
        common.write_jsonl(d / "r", [R("s1", "A", {"TRA1": L()}), R("s1", "B", {"TRA1": L(basis="listed")}), R("s2", "A", {"TRA1": L()}), R("s2", "B", {})])
        subprocess.run([sys.executable, str(common.HERE / "settle.py"), str(d / "r"), str(d), str(d / "o")], check=True, capture_output=True)
        a, b = common.read_jsonl(d / "o"); assert a["positions"]["TRA1"]["basis"] == "listed" and b["positions"]["TRA1"]["pos"] == "unsettled" and b["positions"]["TRA1"]["why"]

def test_refuted_label_is_kept_but_not_counted():
    import review
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); P2 = lambda pos: {"pos": pos, "quote": "q", "basis": "argued", "call": "clear", "why": "w"}
        S = [{"n": f"s{i}", "party": "DR"[i % 2], "part": "random", "name": "Ann Lee", "title": "T", "text": "Tariffs hurt every grower in this state."} for i in range(20)]
        common.write_jsonl(d / "sample.jsonl", S)
        common.write_jsonl(d / "f", [{"n": s["n"], "kind": "position", "positions": {"TRA1": P2("opposes"), "GUN1": P2("unsettled")}} for s in S])
        review.build(d / "f", d, d / "b", "S"); (d / "a").mkdir()
        for bid, k in json.loads((d / "b" / "KEY-RS.json").read_text()).items():
            assert not any(x["q"] == "GUN1" and not x["plant"] for x in k.values())
            (d / "a" / f"{bid}.jsonl").write_text("\n".join(json.dumps({"r": i, "verdict": "weak" if x["plant"] or x["n"] == "s3" else "holds", "because": "b"}) for i, x in k.items()))
        review.apply(d / "b", d / "a", d / "f", d / "o"); o = {r["n"]: r["positions"] for r in common.read_jsonl(d / "o")}
        assert o["s3"]["TRA1"]["pos"] == "disputed" and o["s3"]["TRA1"]["read_as"] == "opposes" and o["s4"]["TRA1"]["pos"] == "opposes" and o["s3"]["GUN1"]["pos"] == "unsettled"

def test_krippendorff_reference():
    src = (common.HERE / "score.py").read_text(encoding="utf-8"); ns = {}
    exec("import collections\n" + src[src.index("def alpha"):src.index("def cells")], ns)
    # two coders, ten binary units, from Krippendorff's 'Computing Krippendorff's Alpha-Reliability' (example B): 0.095
    a, b = "0100000000", "1110010010"
    assert abs(ns["alpha"](list(zip(a, b))) - 0.095) < 0.001

if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("ok", k)
