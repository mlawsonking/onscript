"""A run whose runner was lost, or that died before its job, still pages (2026-12-24)."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from scripts.ops import unpaged_run

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
RUN_313 = json.loads((ROOT / "tests/fixtures/run_a_313_cancelled_job.json").read_text(encoding="utf-8"))["job"]


def _dead_man(conclusion: str) -> dict:
    job = json.loads(json.dumps(RUN_313))
    for step in job["steps"]:
        if step["name"].startswith("Dead-man"):
            step["conclusion"] = conclusion
    return job


def test_the_real_run_that_never_paged_would_page_now():
    assert unpaged_run.verdict("cancelled", [RUN_313]).startswith("page: ")


def test_a_run_that_paged_for_itself_is_not_paged_twice():
    assert unpaged_run.verdict("cancelled", [_dead_man("success")]) == "quiet"


def test_a_lost_runner_no_job_and_an_unreadable_record_all_page():
    lost = _dead_man("cancelled")
    lost["conclusion"] = "failure"
    for jobs in ([lost], [{**lost, "steps": []}], [], None):
        assert unpaged_run.verdict("failure", jobs).startswith("page: "), jobs
    assert unpaged_run.verdict("startup_failure", []).startswith("page: ")
    assert unpaged_run.verdict("success", None) == "quiet"


def test_the_workflow_listens_to_the_three_pipeline_workflows_by_their_current_names():
    alert = yaml.safe_load((WORKFLOWS / "run-alert.yml").read_text(encoding="utf-8"))
    names = {yaml.safe_load((WORKFLOWS / f"{n}.yml").read_text(encoding="utf-8"))["name"]
             for n in ("collect", "assemble", "post")}
    trigger = alert.get("on") or alert.get(True)
    assert set(trigger["workflow_run"]["workflows"]) == names
    assert "write" not in alert["permissions"].values()


def test_the_name_index_refresh_checks_privacy_before_anything_leaves_and_commits_nothing():
    text = (WORKFLOWS / "name-index.yml").read_text(encoding="utf-8")
    assert text.index("pipeline.redact --check data/reference/nomenclature") < text.index("upload-artifact@")
    assert yaml.safe_load(text)["permissions"] == {"contents": "read"}
    assert "git push" not in text and "git commit" not in text


def test_the_name_index_refresh_adds_the_120th_congress_on_the_day_it_is_seated():
    from scripts.ops import name_index_congresses as plan
    assert plan.congresses("2026-12-24") == ["119"]
    assert plan.congresses("2027-01-02") == ["119"]
    assert plan.congresses("2027-01-03") == ["119", "120"]
    job = yaml.safe_load((WORKFLOWS / "name-index.yml").read_text(encoding="utf-8"))["jobs"]["refresh"]
    assert "needs.plan.outputs.congresses" in job["strategy"]["matrix"]["congress"]
    assert job["strategy"]["fail-fast"] is False, "an unpublished 120th must not cancel the 119th"
    build = next(s for s in job["steps"] if s.get("id") == "build")
    # only a Congress with no committed table, and only on govinfo's own 404, may end softly
    script = build["run"]
    assert 'if ! git ls-files --error-unmatch "$published"' in script and '!= "404"' in script
    assert "| tee" not in script and "pipeline.nomenclature_build" in script.split('built=yes')[0]
    for step in job["steps"]:
        assert "| tee" not in step.get("run", "") or step.get("shell") == "bash", "pipefail"


def test_no_workflow_uses_an_action_pinned_to_the_node_20_releases():
    retired = ("11d5960a326750d5", "a26af69be951a213", "ea165f8d65b6e75b", "e8998f949152b193")
    for path in WORKFLOWS.glob("*.yml"):
        assert not any(sha in path.read_text(encoding="utf-8") for sha in retired), path.name
