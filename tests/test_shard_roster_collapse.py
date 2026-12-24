"""Alexandria shard builds collapse cosigned releases: run_shard passes the member roster.

`run_shard` called `normalize_records` without `roster=`, so document_families had no surnames,
the cosigned collapse was off ("COSIGNED COLLAPSE DISABLED"), and one announcement published by
two offices counted once PER OFFICE in every shard's phrase unit counts. The daily run
(pipeline/deterministic.py) always passed it. These tests drive `run_shard` end to end.

What is real and what is stubbed:
  * real: normalize_records, document_families, PhraseEngine.build/_finalize/discipline_index,
    build.coverage_tables, lane_shard_path, util.write_json, and the real roster.load code (a
    fresh copy of pipeline/roster.py, see _real_roster_module) reading a roster file whose
    mirror rebuild is made to fail loudly, so the tests also prove no roster is ever built;
  * stubbed: `load_congress_records` (returns the fixture records instead of reading the mirror);
    ALEX / LANES_DIR / roster._CACHE point into a temporary directory, so nothing is written to
    the repository; and `privacy.person_spans` returns no spans, because the real one needs
    PRIVACY_SALT, which exists only as a GitHub Actions secret. The fixture text is lower case
    and names no person, so the span gate would hold nothing in it anyway.

The cosigned pair is the docs/39 C1 Nevada airports shape (tests/test_s66_joint_collapse.py):
one announcement, two letterheads, each headline naming the other office, texts below the
near-duplicate bar. Two further offices use the same phrase in their own unrelated releases.
"""
from __future__ import annotations

import importlib.util
import json
import tempfile
from contextlib import contextmanager
from pathlib import Path

from pipeline import alexandria, privacy, roster

DAY = "2026-07-09"          # inside the 119th Congress, which has per-lane shards
CONGRESS = 119
PHRASE = "rehabilitate regional airport runways"

_SHARED = (
    "today the delegation announced a federal investment into airports across the state "
    "from the federal aviation administration ensuring that these airports will continue "
    "to serve communities throughout the region for many years to come and that every "
    "traveler benefits from a modern safe and reliable terminal building and runway "
    "surface as the department completes each phase of the awarded grant program"
).split()
_OWN = {
    "a": ("the senior senator said in a statement that this award reflects years of work "
          "with local officials and that the state will keep pressing for further "
          "investment in regional transportation infrastructure now and later").split(),
    "b": ("the junior senator noted separately that community leaders had requested this "
          "funding repeatedly and that the delegation intends to seek additional "
          "appropriations during the coming budget negotiation season ahead").split(),
}

ROSTER = {
    "C001113": {"name": "Catherine Cortez Masto", "party": "D", "chamber": "senate", "state": "NV"},
    "R000608": {"name": "Jacky Rosen", "party": "D", "chamber": "senate", "state": "NV"},
    "S001223": {"name": "Emilia Strong Sykes", "party": "D", "chamber": "house", "state": "OH"},
    "T000001": {"name": "Pat Testmember", "party": "D", "chamber": "house", "state": "CA"},
}


def _record(bioguide: str, url: str, title: str, text: str) -> dict:
    row = ROSTER[bioguide]
    return {"url": url, "title": title, "text": text, "date": DAY,
            "collected_at": "2026-07-10T00:00:00Z",
            "member": {"bioguide_id": bioguide, "name": row["name"], "party": row["party"],
                       "chamber": row["chamber"], "state": row["state"]}}


def _records() -> list[dict]:
    pair_text = {v: " ".join([*_SHARED, PHRASE, *_OWN[v], PHRASE, "."]) for v in ("a", "b")}
    return [
        _record("C001113", "https://www.cortezmasto.senate.gov/news/press-releases/cm-rosen-airports/",
                "Cortez Masto, Rosen Announce Nearly $30 Million for Airports Across Nevada",
                pair_text["a"]),
        _record("R000608", "https://www.rosen.senate.gov/2026/07/09/rosen-cm-airports/",
                "Rosen, Cortez Masto Announce Nearly $30 million in Federal Funding for Airports",
                pair_text["b"]),
        _record("S001223", "https://sykes.house.gov/media/press-releases/sykes-grant",
                "Sykes Secures Federal Grant",
                "the congresswoman secured a grant to " + PHRASE + " in ohio after a long push "
                "with county officials and the state transportation department this spring ."),
        _record("T000001", "https://testmember.house.gov/news/testmember-bill",
                "Testmember Introduces Infrastructure Bill",
                "a new bill would " + PHRASE + " across california while expanding rural "
                "broadband access and repairing aging bridges in several inland counties ."),
    ]


def _real_roster_module():
    """A fresh copy of pipeline/roster.py. Other test files replace `roster.load` at import time
    and never restore it (tests/test_chapters.py, tests/test_privacy_ci_only.py), so the shared
    module's `load` is not the real loader by the time this file runs in the full suite."""
    spec = importlib.util.spec_from_file_location("pipeline._roster_for_shard_test",
                                                  Path(roster.__file__))
    module = importlib.util.module_from_spec(spec)
    module.__package__ = "pipeline"
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


@contextmanager
def _sandbox(roster_content):
    """Point the shard outputs and the roster cache at a temp dir; stub the records and the salt."""
    saved = (alexandria.ALEX, alexandria.LANES_DIR, alexandria.load_congress_records,
             roster.load, privacy.person_spans)
    real = _real_roster_module()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        cache = tmp_path / "reference" / "roster.json"
        if roster_content is not None:
            cache.parent.mkdir(parents=True)
            cache.write_text(json.dumps(roster_content), encoding="utf-8")
        alexandria.ALEX = tmp_path / "alexandria"
        alexandria.LANES_DIR = alexandria.ALEX / "lanes"
        alexandria.load_congress_records = lambda n, lane=None: _records()
        real._CACHE = cache
        real.build_from_mirror = lambda: (_ for _ in ()).throw(
            AssertionError("a shard build must never rebuild the roster from the mirror"))
        roster.load = real.load
        privacy.person_spans = lambda text, statement=None, roster_map=None: []
        try:
            yield tmp_path, cache
        finally:
            (alexandria.ALEX, alexandria.LANES_DIR, alexandria.load_congress_records,
             roster.load, privacy.person_spans) = saved


def _phrase_units(tmp_path: Path, lane: str | None) -> tuple[int, dict]:
    ledger_path = (tmp_path / "alexandria" / f"ledger-{CONGRESS}.json" if lane is None
                   else tmp_path / "alexandria" / "lanes" / f"ledger-{CONGRESS}.{lane}.json")
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    entry = ledger[PHRASE]
    return entry["peak_units"], entry["daily"][DAY]


def _assert_pair_counts_once(lane: str | None) -> None:
    with _sandbox(ROSTER) as (tmp_path, _cache):
        summary = alexandria.run_shard(CONGRESS, lane=lane)
        assert summary["statements"] == 4, summary
        assert summary["norm"]["cosigned_groups"] == 1, summary["norm"]
        peak, day = _phrase_units(tmp_path, lane)
    # Four offices used the phrase, but two of them published ONE announcement: three units.
    assert peak == 3, (peak, day)
    assert day["D"] == 3, day
    assert sorted(day["members_D"]) == ["S001223", "T000001"], day


def test_a_cosigned_pair_counts_as_one_unit_in_a_combined_shard():
    _assert_pair_counts_once(None)


def test_a_cosigned_pair_counts_as_one_unit_in_a_lane_shard():
    _assert_pair_counts_once("propublica")


def _assert_refuses(roster_content) -> None:
    with _sandbox(roster_content) as (tmp_path, cache):
        try:
            alexandria.run_shard(CONGRESS)
        except alexandria.ShardRosterError as exc:
            assert "roster" in str(exc)
        else:
            raise AssertionError("run_shard built a shard without a usable member roster")
        # Nothing was built, and a missing roster was not silently created (empty or otherwise).
        assert not (tmp_path / "alexandria" / f"ledger-{CONGRESS}.json").exists()
        assert not (tmp_path / "alexandria" / f"shard-{CONGRESS}.json").exists()
        assert cache.exists() == (roster_content is not None)


def test_run_shard_refuses_a_missing_roster_and_does_not_write_one():
    _assert_refuses(None)


def test_run_shard_refuses_an_empty_roster():
    _assert_refuses({})


def test_run_shard_refuses_a_roster_with_no_usable_surnames():
    # The collapse needs a surname: a one-word or blank name yields none (surname_words).
    _assert_refuses({"C001113": {"name": "Cher", "party": "D"}, "R000608": {"name": ""}})
