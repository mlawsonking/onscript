"""Run: python test_kit.py  (no network, no model)"""
import json, subprocess, sys, tempfile
from pathlib import Path
import check, common

MD = "=== STATEMENT 01 ===\nTITLE: A\nTEXT:\nI will vote against the new tariffs on lumber.\n\n=== STATEMENT 02 ===\nTITLE: B\nTEXT:\nHappy “Independence Day” to all of our neighbors.\n"
KEY = {"01": "s1", "02": "s2"}
row = lambda s, pos=(), **k: json.dumps({"s": s, "topic": "other", "kind": "other", "positions": list(pos), "off_list": None} | k)
P = lambda q, pos, quote: {"q": q, "pos": pos, "quote": quote}


def test_good_and_quote_folding():
    r, e = check.check_batch(MD, [row("01", [P("TRA1", "opposes", "vote against the new  tariffs on lumber")]), row("02")], KEY)
    assert not e and r[0]["positions"]["TRA1"]["pos"] == "opposes" and r[1]["positions"] == {}
    assert common.quote_ok('Happy "Independence Day" to all of our', MD)

def test_invented_quote_is_dropped():
    r, e = check.check_batch(MD, [row("01", [P("TRA1", "opposes", "I hate every single tariff ever")]), row("02")], KEY)
    assert not e and r[0]["positions"] == {} and r[0]["dropped_quotes"] == 1

def test_incomplete_or_illegal_batches_are_refused():
    for lines in ([row("01")], [row("01"), row("01"), row("02")], [row("01"), row("02"), row("03")], [row("01", topic="x"), row("02")],
                  [row("01", [P("ZZZ", "opposes", "a b c d e")]), row("02")], [row("01", [P("TRA1", "agrees", "a b c d e")]), row("02")], ["nope", row("01"), row("02")]):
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
                pos = {} if i % 4 == 3 else {"TRA1": {"pos": "supports" if i % 2 else "opposes", "quote": "x"}}
                if c == "B" and i == 0: pos = {"TRA1": {"pos": "supports", "quote": "x"}}
                r.append({"n": n, "cond": c, "positions": pos, "dropped_quotes": 0})
        common.write_jsonl(d / "r", r); common.write_jsonl(d / "s", s)
        o = json.loads(subprocess.run([sys.executable, str(common.HERE / "score.py"), str(d / "r"), str(d / "s")], capture_output=True, text=True, check=True).stdout)
        assert o["all"]["opposite_direction"] == 1 and o["all"]["found_by_both"] == 30 and o["all"]["f1"] == 1 and o["all"]["statements_differing"] == 1
        assert 0.9 < o["all"]["alpha"] < 1 and o["party_gap_D_minus_R"][0] == 5.0 and not o["pass"]["opposite_direction"]

def test_krippendorff_reference():
    src = (common.HERE / "score.py").read_text(encoding="utf-8"); ns = {}
    exec("import collections\n" + src[src.index("def alpha"):src.index("def cells")], ns)
    # two coders, ten binary units, from Krippendorff's 'Computing Krippendorff's Alpha-Reliability' (example B): 0.095
    a, b = "0100000000", "1110010010"
    assert abs(ns["alpha"](list(zip(a, b))) - 0.095) < 0.001

if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("ok", k)
