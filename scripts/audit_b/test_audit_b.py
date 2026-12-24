"""Cheap checks for the audit B tooling. Needs no data root and no salt.

  C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/test_audit_b.py

Not registered in tests/run_tests.py on purpose: it reads the committed recompute outputs under
docs/audit-2026-12-22/b, which are an audit snapshot, not a live artifact.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import extract_numbers  # noqa: E402
import run_all  # noqa: E402


def test_extractor_is_deterministic_and_matches_committed():
    a = extract_numbers.build()
    assert a == extract_numbers.build()
    committed = json.loads(extract_numbers.OUT.read_text(encoding="utf-8"))
    assert a == committed, "numbers.json is stale: rerun run_all.py"


def test_compare_rules():
    c = run_all.compare
    assert c("2,321", 2321, {})[0] and not c("2,321", 2300, {})[0]
    assert c("0.83", 0.8349, {})[0] and not c("0.83", 0.8371, {})[0]
    assert c("6.0", 4.6, {"tol": 2.0})[0] and not c("6.0", 3.9, {"tol": 2.0})[0]
    assert c("100", 99.6, {"approx": 1})[0] and not c("100", 98.58, {"approx": 1})[0]
    assert c("177", 177.18, {"rate": 1})[0] and not c("177", 177.18, {})[0]
    assert c("2013-07-17", "2013-07-17", {})[0]


def test_every_token_classified():
    rows = run_all.classify(extract_numbers.build(), run_all.load_values())
    bad = [r["id"] for r in rows if r["status"] == "UNCLASSIFIED"]
    assert not bad, bad[:10]
    for r in rows:
        if r["status"] == "cannot-recompute":
            assert r["reason"] and r["reason"] != "UNMAPPED"


if __name__ == "__main__":
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", name)
    print(f"{n} passed")
