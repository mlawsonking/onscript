"""The methodology and About pages describe the instrument that runs (Constitution Article XVII).

Until 2026-12-22 they said prompt P1 runs and assigns the topic tags (it never has), that a line is
template-written "on rare degraded days" (most lines are), and that a template day costs $0 (34 days
paid for a model text that was then rejected). Built on the committed records (docs/37 rule 2).
"""
from __future__ import annotations

import html
import inspect
import json
import re

from pipeline import config, extract, llm, public_strings, site


def _text(body: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body)))


def _manifests(pattern: str) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((config.DERIVED / "manifest").glob(pattern))]


def test_the_p1_label_matches_the_extractor():
    code = "\n".join(line.split("#")[0] for line in inspect.getsource(extract).splitlines())
    calls_a_model = "submit_batch(" in code or "direct_call(" in code or 'load_prompt("P1")' in code
    assert extract.MODEL_EXTRACTION_IN_USE is calls_a_model is False
    text = _text(site.methodology_body())
    assert public_strings.P1_NOT_IN_USE_NOTE in text and "P1: fragment extraction (not in use)" in text
    assert "exact prompts running in the pipeline" not in text and "is the authority for" not in text
    # The prompt itself is still shown, and its published hash still matches it.
    assert llm.load_prompt("P1")["sha"] == json.loads(
        (config.DERIVED / "symmetry" / "latest.json").read_text(encoding="utf-8"))["prompts_sha"]["P1"]
    saved, extract.MODEL_EXTRACTION_IN_USE = extract.MODEL_EXTRACTION_IN_USE, True
    try:
        in_use = _text(site.methodology_body())
        assert public_strings.P1_IN_USE_NOTE in in_use and "(not in use)" not in in_use
    finally:
        extract.MODEL_EXTRACTION_IN_USE = saved


def test_the_topic_note_describes_the_tagger():
    taxonomy = json.loads(config.TAXONOMY_FILE.read_text(encoding="utf-8"))
    assert "deterministic code that matches" in taxonomy["note"] and "never run" in taxonomy["note"]
    immigration = next(t for t in taxonomy["topics"] if t["id"] == "immigration")
    assert extract._topics_for(f"we discussed {immigration['seeds'][0]}", taxonomy["topics"]) == ["immigration"]


def test_the_model_share_on_the_about_page_is_counted_from_the_day_records():
    days = [(d, data) for d, data in site.all_day_files() if d <= "2026-12-20"]
    share = site.voice_share(days)
    lines = [((data.get("daily_lines") or {}).get(p) or {}) for _d, data in days for p in ("D", "R")
             if isinstance((data.get("daily_lines") or {}).get(p), dict)]
    assert share["lines"] == len(lines) == 328 and share["through"] == "2026-12-20"
    # A stored model line can be re-composed on its page, and never the other way round.
    stored_model = sum(1 for line in lines if line.get("generator") in site.PRODUCTION_GENERATORS)
    assert 0 < share["model"] <= stored_model < share["lines"] / 2
    assert share["recent_days"] == 30 and share["recent_lines"] == 60
    text = _text(site.about_body())
    live = site.voice_share(site.all_day_files())
    assert f"Of the {live['lines']} party lines on the day pages through {live['through']}, {live['model']} (" in text
    assert "rare degraded days" not in text
    assert site._voice_share_sentence(site.voice_share([])) == ""          # nothing published, nothing claimed


def test_a_template_day_is_never_said_to_be_free():
    paid = 0
    for manifest in _manifests("assemble-2*.json"):
        record = json.loads((config.DERIVED / "days" / f"{manifest['day']}.json").read_text(encoding="utf-8"))
        lines = [(record.get("daily_lines") or {}).get(p) or {} for p in ("D", "R")]
        if all(line.get("generator") == "deterministic" for line in lines) \
                and (manifest.get("daily_voice_cost_usd") or 0) > 0:
            paid += 1
    assert paid >= 34, paid
    text = _text(site.methodology_body())
    assert "it is $0" not in text and public_strings.VOICE_COST_NOTE in text


def test_the_coverage_table_says_it_counts_whole_years():
    text = _text(site.methodology_body())
    assert f"statement counts in the public phrase window beginning {config.STAGE1_EPOCH}" not in text
    assert "The counts cover whole years, so they include the few statements dated before" in text
    assert f"Stage-1 phrase statistics begin {config.STAGE1_EPOCH}" in text
