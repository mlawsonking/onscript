"""Releases upstream filed under another member with the same surname (pipeline/attribution.py).

The fixture holds real raw records carrying upstream's own labels, wrong ones included."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

from pipeline import attribution, normalize

FIXTURE = Path(__file__).parent / "fixtures" / "same_surname_releases.json"
SUSAN, MIKE, JOHN, TIM, GREG = "C001035", "C001129", "K000393", "K000402", "M001210"


def _records():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["records"]


def _by_site(site):
    records = [r for r in _records() if urlparse(r["url"]).hostname.endswith(site)]
    assert records, site
    return records, [s["member"] for s in normalize.normalize_records(records, run_id="t")]


def test_the_two_mislabelled_sites_are_credited_to_the_member_whose_site_it_is():
    raw, members = _by_site("collins.senate.gov")
    assert {r["member"]["bioguide_id"] for r in raw} == {MIKE}, "the fixture must carry upstream's error"
    assert [(m["bioguide"], m["party"], m["state"], m["chamber"]) for m in members] == [(SUSAN, "R", "ME", "senate")]
    assert "Susan" in members[0]["name"]
    raw, members = _by_site("kennedy.house.gov")
    assert {r["member"]["bioguide_id"] for r in raw} == {JOHN} and len(raw) == 2
    assert {(m["bioguide"], m["party"], m["state"], m["chamber"]) for m in members} == {(TIM, "D", "NY", "house")}


def test_a_member_who_took_over_a_site_keeps_the_older_releases_moved_there():
    # Dated 2021, when murphy.house.gov was Stephanie Murphy's (D-FL). Greg Murphy (R-NC) wrote it.
    records, members = _by_site("murphy.house.gov")
    assert min(r["date"] for r in records) < "2023-01-03" < max(r["date"] for r in records)
    assert {(m["bioguide"], m["party"]) for m in members} == {(GREG, "R")}


def test_correct_labels_are_left_alone():
    for site, bio in (("kennedy.senate.gov", JOHN), ("collins.house.gov", MIKE), ("crenshaw.house.gov", "C001120")):
        _raw, members = _by_site(site)
        assert {m["bioguide"] for m in members} == {bio}, site


def test_every_condition_is_required():
    def table(**sites):
        return attribution.build_index({"offices": {
            bio: {"name": bio, "intervals": [{"chamber": chamber, "start": "2021-01-03", "end_exclusive": "2023-01-03",
                                              "party": "Democrat", "state": "NY", "official_url": url}]}
            for bio, (chamber, url) in sites.items()}})
    url, day = "https://www.lee.house.gov/news/1", "2022-02-02"
    base = table(WRONG=("Senate", "https://lee.senate.gov"), OWNER=("House", "https://lee.house.gov"))
    assert attribution.correct("WRONG", url, day, index=base)["bioguide"] == "OWNER"
    # nobody owned the site on the date; a host that is not an office's
    assert attribution.correct("WRONG", url, "2024-02-02", index=base) is None
    assert attribution.correct(None, url, "2024-02-02", index=base) is None
    assert attribution.correct("WRONG", "https://example.org/x", day, index=base) is None
    assert attribution.correct("WRONG", "https://www.house.gov/lee", day, index=base) is None
    # the labelled member sat in that chamber, so the site alone does not overrule upstream
    same = table(WRONG=("House", "https://barbaralee.house.gov"), OWNER=("House", "https://lee.house.gov"))
    assert attribution.correct("WRONG", url, day, index=same) is None
    # two listed owners on the date
    two = table(WRONG=("Senate", None), A=("House", "https://lee.house.gov"), B=("House", "https://lee.house.gov"))
    assert attribution.correct("WRONG", url, day, index=two) is None
    assert attribution.correct(None, url, day, index=two) is None


def test_an_unlabelled_release_is_credited_to_the_one_member_whose_site_it_is():
    """Upstream left these without a member, and all five senators are of one party."""
    for site, bio in (("www.boozman.senate.gov", "B001236"), ("www.kennedy.senate.gov", JOHN),
                      ("www.lgraham.senate.gov", "G000359")):
        got = attribution.correct(None, f"https://{site}/public/index.cfm/x", "2026-07-01")
        assert (got["bioguide"], got["party"], got["chamber"]) == (bio, "R", "senate")
    # Party leadership and caucus sites belong to no one member.
    for site in ("democrats.senate.gov", "www.majorityleader.gov", "www.speaker.gov",
                 "www.republicanleader.senate.gov", "democraticleader.house.gov"):
        assert attribution.correct(None, f"https://{site}/x", "2026-10-01") is None, site


def test_the_raw_record_is_not_changed_and_the_run_reports_the_count():
    records = _records()
    before = json.dumps(records, sort_keys=True)
    normalize.normalize_records(records, run_id="t")
    assert json.dumps(records, sort_keys=True) == before
    assert normalize.normalize_records.last_stats["reattributed"] == 3
