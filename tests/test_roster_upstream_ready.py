"""The January roster check says READY only for a complete House and Senate."""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

from pipeline import denominators

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("roster_upstream_ready", ROOT / "scripts" / "roster_upstream_ready.py")
ready = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ready)

DAY = "2027-01-03"


def _next_congress(limit: int) -> dict:
    """The committed roster with the first `limit` House terms ending on the boundary renewed."""
    table, n = copy.deepcopy(denominators.load_roster()), 0
    for row in table["offices"].values():
        for i in list(row["intervals"]):
            if i["end_exclusive"] != DAY:
                continue
            if i["chamber"] == "House":
                n += i["voting_status"] == "voting"
                if n > limit:
                    continue
            row["intervals"].append({**i, "start": DAY, "end_exclusive": "2029-01-03"})
    return table


def test_the_committed_roster_is_ready_on_its_last_day_and_not_the_day_after():
    table = denominators.load_roster()
    if denominators.roster_horizon(table) != "2027-01-02":
        return      # refreshed for the 120th: the boundary this pins is behind us
    assert ready.judge(table, "2027-01-02")[0]
    assert not ready.judge(table, DAY)[0]


def test_part_of_the_new_house_is_not_ready():
    if denominators.roster_horizon() != "2027-01-02":
        return
    ok, line = ready.judge(_next_congress(300), DAY)
    assert not ok and line.startswith("NOT YET") and "300 voting House" in line
    assert ready.judge(_next_congress(10_000), DAY)[0]
