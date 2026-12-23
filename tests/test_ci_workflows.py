"""Rules every workflow keeps, each one cheap and each one something that went wrong or nearly did.

The first is the October outage: `ubuntu-latest` moved to an image without Python 3.12.10 and every
workflow failed at setup for two weeks. The rest are what a second reader checks by hand.
"""
from __future__ import annotations

import fnmatch
import re
from pathlib import Path

import yaml   # requirements-test.lock; never a production dependency

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.y*ml"))
PRODUCTION_PYTHON = "3.12.10"
RUNNER = "ubuntu-24.04"

# Everything in an event another person can choose, wherever GitHub puts it.
UNTRUSTED = re.compile(r"\$\{\{[^}]*\b(?:github\.event\b|github\.head_ref|github\.ref_name|inputs\.)")


def _load(path: Path) -> dict:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    document["on"] = document.pop(True, document.get("on"))   # YAML 1.1 reads the key `on` as true
    return document


DOCUMENTS = {path.name: _load(path) for path in WORKFLOWS}


def _jobs():
    for name, document in DOCUMENTS.items():
        for job, body in document["jobs"].items():
            yield f"{name}:{job}", body


def _steps():
    for where, body in _jobs():
        for step in body.get("steps") or []:
            yield where, step


def latest_labels(text: str) -> list[str]:
    """Runner labels that move, anywhere outside a comment: runs-on, a matrix, an expression."""
    code = "\n".join(re.sub(r"(^|\s)#.*", "", line) for line in text.splitlines())
    return re.findall(r"\b[\w.]+-latest\b(?!/)", code)


def test_there_are_workflows_to_check():
    assert len(DOCUMENTS) >= 10 and len(list(_jobs())) >= 12


def test_no_runner_label_moves_on_its_own():
    allowed = {"data-latest", "assemble-latest", "collect-latest"}   # a release tag and two file names
    for path in WORKFLOWS:
        moving = set(latest_labels(path.read_text(encoding="utf-8"))) - allowed
        assert not moving, f"{path.name}: {moving}"
    for where, body in _jobs():
        assert body["runs-on"] == RUNNER, f"{where} runs on {body['runs-on']}"


def test_the_label_check_sees_every_place_a_label_hides():
    assert latest_labels("    runs-on: ubuntu-latest") == ["ubuntu-latest"]
    assert latest_labels("        os: [macos-latest, windows-latest]") == ["macos-latest", "windows-latest"]
    assert latest_labels("runs-on: ${{ inputs.os || 'ubuntu-latest' }}") == ["ubuntu-latest"]
    assert latest_labels("# ubuntu-latest moved\n    runs-on: ubuntu-24.04  # not ubuntu-latest") == []


def test_every_job_has_a_time_limit():
    """Without one a hung job holds the concurrency group for GitHub's default of six hours."""
    for where, body in _jobs():
        assert isinstance(body.get("timeout-minutes"), int), f"{where} has no timeout-minutes"


def test_every_job_that_sets_up_python_uses_the_production_version():
    versions = {where: step["with"]["python-version"] for where, step in _steps()
                if str(step.get("uses", "")).startswith("actions/setup-python@")}
    assert versions and set(versions.values()) == {PRODUCTION_PYTHON}, versions


def test_each_action_is_pinned_to_one_commit_across_the_repository():
    pins: dict[str, set[str]] = {}
    for where, step in _steps():
        if "uses" in step:
            action, _, commit = step["uses"].partition("@")
            assert re.fullmatch(r"[0-9a-f]{40}", commit), f"{where}: {step['uses']}"
            pins.setdefault(action, set()).add(commit)
    assert "actions/checkout" in pins
    assert not {action: sorted(found) for action, found in pins.items() if len(found) > 1}


def test_every_workflow_states_its_permissions():
    for name, document in DOCUMENTS.items():
        assert isinstance(document.get("permissions"), dict), f"{name} inherits the default token"


def test_nothing_another_person_wrote_is_pasted_into_a_shell():
    for where, step in _steps():
        assert not UNTRUSTED.search(str(step.get("run", ""))), f"{where}: {step.get('name')}"
        assert not UNTRUSTED.search(str((step.get("with") or {}).get("script", ""))), where


def test_no_workflow_gives_a_pull_request_a_secret():
    """pull_request_target runs with this repository's secrets, so nothing may use it at all."""
    for name, document in DOCUMENTS.items():
        assert "pull_request_target" not in document["on"], name
    assert [name for name, document in DOCUMENTS.items() if "pull_request" in document["on"]] == ["tests.yml"]


# --- tests.yml itself ----------------------------------------------------------------------------------

TESTS = DOCUMENTS["tests.yml"]


def test_a_pull_request_runs_the_hermetic_suite_with_nothing_to_steal():
    assert TESTS["permissions"] == {"contents": "read"}
    job = TESTS["jobs"]["hermetic"]
    assert "if" not in job and "permissions" not in job, "it is the required check, so it always runs"
    assert "secrets." not in str(job) and "github.token" not in str(job) and "env" not in job
    checkout = next(step for step in job["steps"] if "checkout" in step.get("uses", ""))
    assert checkout["with"]["persist-credentials"] is False
    assert [step["run"] for step in job["steps"] if "run" in step][-1] == "python tests/run_tests.py --hermetic"
    for name, other in TESTS["jobs"].items():
        if name != "hermetic":
            assert "github.ref == 'refs/heads/main'" in other["if"], name
            assert "github.event_name != 'pull_request'" in other["if"], name


def test_the_salt_reaches_one_step_and_the_topic_reaches_one_other():
    holders = {}
    for name, job in TESTS["jobs"].items():
        assert "secrets." not in str({key: value for key, value in job.items() if key != "steps"}), name
        for step in job["steps"]:
            for secret in re.findall(r"secrets\.(\w+)", str(step)):
                holders.setdefault(secret, []).append((name, step.get("run", "").split("\n")[0]))
    assert set(holders) == {"PRIVACY_SALT", "NTFY_TOPIC"}
    assert holders["PRIVACY_SALT"] == [("real-privacy-list", "python tests/run_tests.py --salt-only")]
    assert [name for name, _run in holders["NTFY_TOPIC"]] == ["page"]


def test_pull_requests_are_never_filtered_and_data_commits_do_not_start_a_run():
    triggers = TESTS["on"]
    assert "pull_request" in triggers and not triggers["pull_request"], "a filter would strand the check"
    assert triggers["push"]["branches"] == ["main"]
    ignored = triggers["push"]["paths-ignore"]

    def starts_a_run(*changed):
        return not all(any(fnmatch.fnmatch(path, pattern) for pattern in ignored) for path in changed)

    # What the three daily workflows stage, read from them rather than restated.
    staged = set()
    for name in ("collect.yml", "assemble.yml", "post.yml"):
        for line in re.findall(r"git add (?:-- )?(.+)", (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")):
            staged |= {part.replace("*", "x") for part in line.split()}
    assert {"data/derived", "site/public"} <= staged, staged
    for path in staged:
        assert not starts_a_run(path if path.endswith(".json") else f"{path}/x.json"), path
    for path in ("pipeline/site.py", "tests/_suite.py", "data/reference/privacy-forms.json", "docs/x.md",
                 "requirements.lock", ".claude/hooks/governance_guard.py", "a-new-folder/x.py"):
        assert starts_a_run(path, "data/derived/days/2026-01-01.json"), path


def test_one_page_covers_every_way_main_can_go_red():
    page = TESTS["jobs"]["page"]
    assert set(page["needs"]) == set(TESTS["jobs"]) - {"page"}
    assert "always()" in page["if"]
    for needed in page["needs"]:
        assert f"needs.{needed}.result != 'success'" in page["if"], needed
    assert "https://ntfy.sh/${NTFY_TOPIC}" in page["steps"][0]["run"]


def test_the_test_packages_are_hash_locked_and_stay_out_of_production():
    def packages(name):
        lines = (ROOT / name).read_text(encoding="utf-8").splitlines()
        return {line.split("==")[0].lower() for line in lines if re.match(r"[A-Za-z]", line)}

    assert packages("requirements.lock") == {"pillow"}
    assert packages("requirements-test.lock") == {"pyyaml"}
    text = (ROOT / "requirements-test.lock").read_text(encoding="utf-8")
    assert "\n-r requirements.lock\n" in text and text.count("--hash=sha256:") == 3
    for where, step in _steps():
        run = str(step.get("run", ""))
        if "pip install" in run:
            assert "--require-hashes" in run, where
            assert ("requirements-test.lock" in run) == where.startswith("tests.yml:"), where
