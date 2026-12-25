"""A release that names a suppressed person is counted but never linked (audit D check 4, 2026-12-25)."""
from __future__ import annotations

from pipeline import duet, phrase_evidence, privacy, run_assemble

DAY = "2026-02-09"
GRAM = "equal justice under law"
LABEL = privacy.label_for("0" * 64)


def _s(i, *, extra="", party="D", title=""):
    return {"id": f"s{i}", "lane": 1, "published_at": DAY, "syndicated": False, "joint_group": None,
            "congress": 119, "title": title, "url": f"https://member{i}.house.gov/release",
            "text": f"We demand {GRAM} for every American. {extra}",
            "member": {"bioguide": f"B{i:06d}", "name": f"Member {i}", "party": party, "state": "CA"}}


def test_the_label_and_a_masked_title_both_mark_a_release():
    assert not privacy.source_is_masked(_s(1))
    assert privacy.source_is_masked(_s(1, extra=f"She spoke of {LABEL}."))
    assert privacy.source_is_masked(_s(1, title=f"Statement on {LABEL}"))
    assert not privacy.source_is_masked({"url": None, "title": None, "text": None})


def test_phrase_evidence_never_links_a_masked_release():
    rows = [_s(i) for i in range(1, 4)] + [_s(4, extra=f"She spoke of {LABEL}.")]
    out = phrase_evidence._build_one(GRAM, DAY, rows, {})
    assert out["grounded_offices"] == 3
    assert {r["url"] for r in out["receipts"]} == {r["url"] for r in rows[:3]}


def test_a_claim_cites_the_next_office_instead():
    rows = [_s(1, extra=f"She spoke of {LABEL}.")] + [_s(i) for i in range(2, 5)]
    tp = {"label": GRAM, "statements": [r["id"] for r in rows],
          "fragments": [{"statement": r["id"], "text": f"We demand {GRAM} for every American."} for r in rows]}
    cites = run_assemble._citations(tp, {r["id"]: r for r in rows}, {})
    assert [c["url"] for c in cites] == [r["url"] for r in rows[1:]]


def test_a_duet_never_quotes_from_a_masked_release():
    rows = [_s(1, extra=f"She spoke of {LABEL}."), _s(2)]
    cites = duet.side_citations(GRAM, rows, {})
    assert [c["url"] for c in cites] == [rows[1]["url"]]
