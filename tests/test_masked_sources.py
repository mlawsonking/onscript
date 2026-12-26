"""A release that names a suppressed person is counted but never linked (audit D check 4, 2026-12-25)."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from pipeline import duet, phrase_evidence, privacy, run_assemble, site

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


def test_a_phrase_that_carries_the_label_without_its_brackets_is_never_shown():
    """The tokenizer drops the brackets, so the phrase reads "of private-individual-00000000 surname"."""
    from pipeline import phrases
    text = f"We remember the family of {LABEL} Tolliver and their neighbors today."
    grams = {g for g, _n in phrases._doc_ngrams(text, None, hold_person_spans=False) if "private-individual" in g}
    assert grams and all(privacy.is_suppressed(g) for g in grams)
    counted = {g for g, _n in phrases._doc_gram_rows(text, None)}     # and the ledger never holds one
    assert counted and not any("private-individual" in g or "tolliver" in g for g in counted)
    assert not privacy.is_suppressed("a private individual spoke")
    rows = [{"ngram": g, "party": "D", "day_peak": 5} for g in grams]
    assert privacy.filter_rows(rows)[0] == []


def test_phrase_evidence_counts_a_masked_release_and_withholds_only_its_link():
    rows = [_s(i) for i in range(1, 4)] + [_s(4, extra=f"She spoke of {LABEL}.")]
    out = phrase_evidence._build_one(GRAM, DAY, rows, {})
    assert out["grounded_offices"] == out["grounded_units"] == out["counts"]["D"] == 4
    assert out["links_withheld"] == 1
    assert [r["url"] for r in out["receipts"]] == [r["url"] for r in rows[:3]] + [""]
    assert out["receipts"][-1]["link_withheld"] is True and rows[3]["url"] not in json.dumps(out)
    assert "links_withheld" not in phrase_evidence._build_one(GRAM, DAY, rows[:3], {})


def test_a_page_with_two_links_and_one_withheld_keeps_its_evidence_and_says_so():
    rows = [_s(1), _s(2), _s(3, extra=f"She spoke of {LABEL}.")]
    record = phrase_evidence._build_one(GRAM, DAY, rows, {})
    page = site.phrase_evidence_body(
        {"ngram": GRAM, "slug": "g", "series": [{"day": DAY, "D": 3, "R": 0, "I": 0}]},
        evidence={"phrases": {"g": record}})
    assert page.count(">source</a>") == 2 and page.count("link withheld for privacy") == 1
    assert "grounded in 3 distinct" in page and "1 of the 3 is counted here without a link" in page
    assert "Member 3" in page and rows[2]["url"] not in page and LABEL not in page
    assert not privacy.is_suppressed(page)


def test_a_joint_release_shows_the_office_whose_link_can_be_shown():
    rows = [_s(1, extra=f"She spoke of {LABEL}."), _s(2)]
    for row in rows:
        row["joint_group"] = "joint:one"
    out = phrase_evidence._build_one(GRAM, DAY, rows, {})
    assert out["grounded_units"] == 1 and out["grounded_offices"] == 2
    assert [r["url"] for r in out["receipts"]] == [rows[1]["url"]] and "links_withheld" not in out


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


def test_a_bill_title_that_names_a_masked_person_never_enters_the_public_table():
    """The 2026-12-23 table carried one: an official title is a public record, and the file is ours."""
    import zipfile

    import _suite
    from pipeline import nomenclature_build as build

    name = max(_suite.SUITE_FORMS, key=len).title()
    titles = [f"Safe Harbors Number {word} Act" for word in
              (f"{a}{b}" for a in "abcdefghijk" for b in "lmnopqrstuv")] + [f"{name} Justice Act"]
    xml = "<billStatus><bill><type>HR</type><number>{n}</number><titles><item><titleTypeCode>{c}</titleTypeCode>" \
          "<title>{t}</title></item></titles></bill></billStatus>"

    def fetch(congress, bill_type, dest=None):
        path = Path(tmp) / f"{bill_type}.zip"
        with zipfile.ZipFile(path, "w") as z:
            for n, title in enumerate(titles if bill_type == "hr" else []):
                z.writestr(f"{n}.xml", xml.format(n=n, c=min(build.TITLE_TYPE_ALLOW), t=title))
        return path

    saved, build.fetch_billstatus = build.fetch_billstatus, fetch
    try:
        with tempfile.TemporaryDirectory() as tmp:
            table = build.build_bill_titles(119, progress=False)
    finally:
        build.fetch_billstatus = saved
    assert len(table["names"]) == 121 and table["title_items"]["withheld_for_privacy"] == 1
    assert not any(privacy.contains_admitted_form(k) for k in table["names"])


def test_the_name_index_builder_refuses_to_start_without_the_privacy_gate():
    from pipeline import nomenclature_build as build

    def closed(_text):
        raise privacy.PrivacyGateError("no salt")

    saved, privacy.contains_admitted_form = privacy.contains_admitted_form, closed
    fetched = []
    saved_build, build.build_bill_titles = build.build_bill_titles, lambda c: fetched.append(c)
    try:
        build.main(["--congresses", "119", "--skip-committees", "--skip-verdicts"])
        raise AssertionError("the builder ran without the privacy gate")
    except privacy.PrivacyGateError:
        assert not fetched
    finally:
        privacy.contains_admitted_form, build.build_bill_titles = saved, saved_build
