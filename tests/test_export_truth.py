"""The exports and the status page say what the manifests say (Constitution Article XVII).

Until 2026-12-22 days.csv read `degraded` from the day record, which never carried it, so all 166 rows
said False while 12 manifests said True. The status page printed one publication streak that counted
the 14 days assembled together on 2026-11-11 as if each had been published on its day.
"""
from __future__ import annotations

import csv
import io
import json
import re

from pipeline import config, corrections, site, status_exports

# (measured day, assembled on), copied from the committed manifests around the 2026-11-11 catch-up.
REAL_ASSEMBLIES = (
    ("2026-10-26", "2026-10-27"), ("2026-10-27", "2026-10-28"), ("2026-10-28", "2026-11-11"),
    ("2026-10-29", "2026-11-11"), ("2026-10-30", "2026-11-11"), ("2026-10-31", "2026-11-11"),
    ("2026-11-01", "2026-11-11"), ("2026-11-02", "2026-11-11"), ("2026-11-03", "2026-11-11"),
    ("2026-11-04", "2026-11-11"), ("2026-11-05", "2026-11-11"), ("2026-11-06", "2026-11-11"),
    ("2026-11-07", "2026-11-11"), ("2026-11-08", "2026-11-11"), ("2026-11-09", "2026-11-11"),
    ("2026-11-10", "2026-11-11"), ("2026-11-11", "2026-11-13"), ("2026-11-12", "2026-11-13"),
    ("2026-11-13", "2026-11-14"),
)


def _history(rows=REAL_ASSEMBLIES):
    return [(f"assemble-{day}.json", {"day": day, "generated_at": f"{on}T19:00:00Z",
                                      "publication_state": "published", "unattended": True,
                                      "degraded": False, "forced_finalize": False})
            for day, on in rows]


def _live():
    return status_exports.load_manifest_inputs(config.DERIVED / "manifest")


def test_the_caught_up_days_are_counted_beside_the_streak():
    streaks = status_exports.build_status({}, _history(), [])["streaks"]
    assert streaks["publication"]["value"] == 19 and streaks["publication"]["caught_up_days"] == 14
    # 11-08, 11-09 and 11-10 were each within three days, and are still part of the catch-up.
    assert streaks["publication_on_time"]["value"] == 3
    page = site.status_body(status_exports.build_status({}, _history(), []))
    assert "Days in a row with a published record:</strong> 19, 14 of them assembled afterwards" in page
    assert "Days in a row published on time:</strong> 3." in page
    assert "Publication streak" not in page


def test_no_catch_up_means_the_two_counts_agree_and_nothing_is_said_of_one():
    model = status_exports.build_status({}, _history(REAL_ASSEMBLIES[-3:]), [])
    assert model["streaks"]["publication"]["value"] == model["streaks"]["publication_on_time"]["value"] == 3
    assert "catch-up" not in site.status_body(model)
    empty = status_exports.build_status({}, [])["streaks"]
    assert empty["publication"]["value"] is None and empty["publication_on_time"]["value"] is None


def test_a_missing_day_ends_the_streak_instead_of_being_stepped_over():
    rows = [row for row in REAL_ASSEMBLIES if row[0] != "2026-11-12"]
    streaks = status_exports.build_status({}, _history(rows), [])["streaks"]
    assert streaks["publication"]["value"] == 1 and streaks["clean_run"]["value"] == 1


def test_the_live_streaks_are_consistent():
    inputs, history = _live()
    streaks = status_exports.build_status(inputs, history, corrections.load())["streaks"]
    whole, on_time = streaks["publication"], streaks["publication_on_time"]
    assert 0 <= on_time["value"] <= whole["value"]
    assert whole["caught_up_days"] <= whole["value"] - on_time["value"]
    late = status_exports.caught_up_days(history)
    assert {day for day, _ in REAL_ASSEMBLIES[2:16]} <= late   # a later repair keeps a day late


def test_every_day_row_carries_its_manifests_degraded_flag_or_nothing():
    _, history = _live()
    recorded = status_exports.degraded_by_day(history)
    days = site.all_day_files()
    rows = list(csv.DictReader(io.StringIO(status_exports.days_csv(days, recorded).decode("utf-8"))))
    assert len(rows) == len(days) >= 160
    for row in rows:
        expected = recorded.get(row["day"])
        assert row["degraded"] == ("" if expected is None else str(expected)), row
    assert {"True", "False"} <= {row["degraded"] for row in rows}
    # The JSON exports take the same value, and none of them invents one without a manifest.
    status = {"generated_at": None}
    static = status_exports.static_exports(status, days, {}, {"sha256": "x"}, degraded=recorded)
    api = status_exports.experimental_exports(status, days, {}, [], {"sha256": "x"}, degraded=recorded)
    for blob, pick in ((static["api/v1/days.json"], lambda p: p),
                       (api["api/v1/resources/days.json"], lambda p: p["days"])):
        for row in pick(json.loads(blob)["payload"]):
            assert row["degraded"] is recorded.get(row["day"]), row["day"]
    assert static["api/v1/days.csv"] == api["api/v1/exports/days.csv"]
    assert b",False," not in status_exports.days_csv([("2026-12-21", {})])


def test_the_api_page_claims_only_what_the_exports_hold():
    page = status_exports.api_documentation()
    assert "Every number" not in page
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", page))
    assert "do not hold every number on the site" in text
    # The places it sends a reader for the rest exist and hold what it says.
    for folder in ("days", "manifest", "cost"):
        assert f"data/derived/{folder}" in text and (config.DERIVED / folder).is_dir()
    record = json.loads((config.DERIVED / "days" / "2026-12-18.json").read_text(encoding="utf-8"))
    assert record["participation"]["R"] and any(tp["citations"] for tp in record["talking_points"]["R"])
