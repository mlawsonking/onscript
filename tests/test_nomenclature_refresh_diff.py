"""docs/07 P14 step 3: the old-against-new name-index measurement (scripts/nomenclature_refresh_diff.py).

Small invented tables for the logic, and the committed day records for the production shape.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline import config, nomenclature  # noqa: E402
from scripts import nomenclature_refresh_diff as refresh  # noqa: E402


def _tables(directory: Path, names, verdicts) -> Path:
    directory.mkdir()
    (directory / "bill-titles-119.json").write_text(json.dumps({"names": names}), encoding="utf-8")
    (directory / "committee-names.json").write_text(json.dumps({"names": {}}), encoding="utf-8")
    (directory / "verdicts-119.json").write_text(json.dumps(
        {"verdicts": {k: {"ratio": r, "cite": "x", "lane": "bill"} for k, r in verdicts.items()}}),
        encoding="utf-8")
    return directory


def test_the_diff_separates_unmeasured_from_below_the_ratio():
    floor = config.NOMENCLATURE_RATIO_MIN
    with tempfile.TemporaryDirectory() as raw:
        old = _tables(Path(raw) / "old", {"a act": "1", "b act": "2"},
                      {"kept": floor, "gone": 1.0, "fell": floor, "rose": floor - 0.01})
        new = _tables(Path(raw) / "new", {"b act": "2", "c act": "3"},
                      {"kept": floor, "fell": floor - 0.01, "rose": floor})
        out = refresh.diff_tables(old, new, 119)
    assert out["bill_titles"]["added"] == ["c act"] and out["bill_titles"]["removed"] == ["a act"]
    verdicts = out["verdicts"]
    assert verdicts["gained"] == ["rose"] and verdicts["lost"] == ["fell", "gone"]
    assert verdicts["lost_no_longer_measured"] == ["gone"] and verdicts["lost_below_ratio"] == ["fell"]


def test_a_published_line_is_found_in_the_real_day_records():
    """2026-11-19 printed "the bipartisan american affordability" in both parties' lines (corrections
    entry corr-2026-11-23-name-index-snapshot-stale). A table that newly names it must report both."""
    phrase = "the bipartisan american affordability"
    with tempfile.TemporaryDirectory() as raw:
        old = _tables(Path(raw) / "old", {}, {})
        new = _tables(Path(raw) / "new", {}, {phrase: 1.0})
        out = refresh.measure(old, new, 119, "2026-11-19")
    lines = {(c["day"], c["party"]) for c in out["changes"] if c["surface"] == "talking_point"}
    assert {("2026-11-19", "D"), ("2026-11-19", "R")} <= lines
    assert "2026-11-19" in out["affected_days_daily_line_or_post"]


def test_a_new_congress_is_compared_with_the_table_that_judged_it_and_only_on_its_own_days():
    phrase = "the bipartisan american affordability"      # printed 2026-11-19, a 119th day
    with tempfile.TemporaryDirectory() as raw:
        old = _tables(Path(raw) / "old", {}, {phrase: 1.0})
        new = _tables(Path(raw) / "new", {}, {phrase: 1.0})
        (new / "verdicts-120.json").write_text(json.dumps({"verdicts": {"x": {"ratio": 1.0}}}), encoding="utf-8")
        assert refresh._judging(old, 120) == refresh._load(old, "verdicts-119.json")
        assert refresh._judging(new, 120)["verdicts"].keys() == {"x"}
        assert refresh.measure(old, new, 120, "2026-11-01")["items_by_surface"] == {}


def test_the_script_tags_what_the_live_gate_tags():
    table = json.loads((config.REFERENCE / "nomenclature" / "verdicts-119.json").read_text(encoding="utf-8"))
    ours = refresh.tagged(table)
    sample = sorted(table["verdicts"])[::50]
    assert sample
    for phrase in sample:
        assert (phrase in ours) == bool(nomenclature.is_nomenclature(phrase, 119)), phrase
