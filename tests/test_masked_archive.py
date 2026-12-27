"""The public archive keeps no address of a release that names a masked person, and no rest of the name.

Audit D check 4: on 2026-12-26 all 121 masked releases in `state.tar.gz` still carried their address, and in
all 121 a capitalised word stood beside the mask. Names here are fruit (tests/test_privacy.py)."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from pipeline import alarm_daily, attribution, phrase_evidence, privacy, redact
from tests.test_privacy import gate

URL = "https://www.collins.senate.gov/newsroom/statement-on-a-death"
TEXT = "We mourn Jane Quincewood Tolliver, and the farm bill passed."


def _record(url=URL, text=TEXT, title="A statement"):
    return {"url": url, "title": title, "text": text, "date": "2026-02-09", "member": {"bioguide_id": "C001035"}}


def test_a_masked_release_loses_its_address_and_the_rest_of_the_name():
    with gate(forms=["quincewood"]):
        out, n = redact.redact_obj(_record())
        assert n == 3                                   # the form, the rest of the name, the address
        assert "Jane" not in out["text"] and "Tolliver" not in out["text"] and "statement-on-a-death" not in out["url"]
        assert out["text"].startswith("We mourn <private-individual-") and out["text"].endswith(">, and the farm bill passed.")
        assert privacy.source_is_masked(out) and privacy.is_suppressed(out["text"])
        # Attribution reads the site, so a release can be credited exactly as before.
        assert attribution._host(out["url"]) == attribution._host(URL)


def test_a_second_pass_changes_nothing():
    """The archive is redacted every day: a pass that took more words each time would eat the release."""
    with gate(forms=["quincewood"]):
        titled = "Jane Quincewood Tolliver Is Remembered By All Of Us In This Great State"
        once, _n = redact.redact_obj(_record(text=titled))
        twice, n = redact.redact_obj(once)
        assert n == 0 and twice is once and "In This Great State" in once["text"]


def test_a_release_masked_under_the_old_rule_is_finished():
    with gate(forms=["quincewood"]):
        for label in (privacy.label_for("0" * 64), "<private-individual-A>", "<private-individual>"):
            out, n = redact.redact_obj(_record(text=f"We mourn {label} Tolliver today."))
            assert n == 2 and "Tolliver" not in out["text"] and "withheld-" in out["url"], label
            assert privacy._LABEL_RE.search(out["text"]) and redact.redact_obj(out)[1] == 0, label


def test_two_withheld_addresses_stay_distinct_and_the_code_is_keyed():
    import hashlib
    with gate():
        a, b = privacy.withhold_address(URL), privacy.withhold_address(URL + "-2")
        assert a != b and privacy.withhold_address(a) == a
        assert hashlib.sha256(URL.encode()).hexdigest()[:16] not in a


def test_a_release_without_a_mask_is_untouched():
    with gate(forms=["quincewood"]):
        rec = _record(text="Jane Tolliver spoke about the Farm Bill.")
        out, n = redact.redact_obj(rec)
        assert out is rec and n == 0


def test_the_masking_moves_no_phrase():
    """The engine already reads the label and its neighbours as one private span."""
    from pipeline import phrases
    label = privacy.label_for("0" * 64)
    old = f"The family of Jane {label} Tolliver deserves equal justice under law today."
    new, folded = privacy.take_whole_name(old)
    assert folded == 1
    assert sorted(phrases._doc_gram_rows(old, None)) == sorted(phrases._doc_gram_rows(new, None))
    # A done label holds its own neighbours only: capitals beyond them are read as before.
    titled = f"Jane {label} Tolliver Is Remembered By Many Farmers And Ranchers In Ohio."
    done, _n = privacy.take_whole_name(titled)
    assert sorted(phrases._doc_gram_rows(titled, None)) == sorted(phrases._doc_gram_rows(done, None))


def test_a_file_cleared_under_the_old_rule_is_read_again():
    with gate(forms=["quincewood"]), tempfile.TemporaryDirectory() as d:
        root = Path(d)
        path, cache = root / "2026-02.jsonl", root / redact.CACHE_NAME
        label = privacy.label_for("0" * 64)
        path.write_text(json.dumps(_record(text=f"We mourn {label} Tolliver.")) + "\n", encoding="utf-8")
        key = str(path).replace("\\", "/")
        cache.write_text(json.dumps({"forms_fingerprint": privacy.forms_fingerprint(),
                                     "files": {key: redact._sha256(path)}}), encoding="utf-8")
        assert redact.redact_tree([root], check=True, verbose=False)["occurrences"] == 2     # the drill sees it
        assert redact.redact_tree([root], cache_path=cache, verbose=False)["scanned"] == 1
        assert "Tolliver" not in path.read_text(encoding="utf-8")
        assert redact.redact_tree([root], check=True, verbose=False)["occurrences"] == 0
        assert redact.redact_tree([root], cache_path=cache, verbose=False)["skipped"] == 1


def _statement(i, extra=""):
    return {"id": f"s{i}", "lane": 1, "published_at": "2026-02-09", "joint_group": None, "title": "",
            "url": f"https://member{i}.house.gov/r", "text": f"We demand equal justice under law. {extra}",
            "member": {"bioguide": f"B{i:06d}", "name": f"Member {i}", "party": "D", "state": "CA"}}


def test_a_name_admitted_today_reaches_the_receipts_cached_yesterday():
    gram, slug = "equal justice under law", "equal-justice-under-law"
    rows = [_statement(i) for i in range(1, 4)] + [_statement(4, "Quincewood spoke.")]
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "phrases").mkdir()
        (root / "phrases" / f"{slug}.json").write_text(json.dumps(
            {"ngram": gram, "slug": slug, "series": [{"day": "2026-02-09", "D": 4, "R": 0, "I": 0}]}), encoding="utf-8")

        def links():
            art, stats = phrase_evidence.build_phrase_evidence(rows, root, cache_path=root / "c.json", rmap={})
            return [r["url"] for r in art["phrases"][slug]["receipts"]], stats
        with gate(forms=["marrowbane"]):
            assert rows[3]["url"] in links()[0]
            assert links()[1]["cache_hits"] == 1
        with gate(forms=["marrowbane", "quincewood"]):
            urls, stats = links()
            assert stats["cache_misses"] == 1 and rows[3]["url"] not in urls and "" in urls


def test_the_alarm_log_drops_a_link_masked_since():
    log = {"alarms": [{"day": "2026-02-09", "status": "alarm", "words": [], "new_words": 0, "receipts": {
        "D": [{"member": "Member 1", "url": "https://member1.house.gov/r"},
              {"member": "Member 2", "url": "https://member2.house.gov/r"}], "R": []}}]}
    with gate(forms=["quincewood"]):
        masked = alarm_daily.masked_links(log, [_statement(1), _statement(2, "Quincewood spoke.")])
        assert masked == {"https://member2.house.gov/r"}
        out = alarm_daily.update_log(log, [], "2026-02-10", masked)
        assert [r["url"] for r in out["alarms"][0]["receipts"]["D"]] == ["https://member1.house.gov/r"]
        assert alarm_daily.masked_links({}, [_statement(2, "Quincewood spoke.")]) == frozenset()
