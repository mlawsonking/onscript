"""A cancelled collect, assemble or post run pages at once (2026-12-23).

RUN A #313 was cancelled on 2026-12-23 at 11:40 UTC, 57 minutes into a 240-minute budget, while
the redaction step was running. Its dead-man step was `if: failure()`. GitHub's failure() is false
for a cancelled job, so the step was skipped and nothing paged until the watchdog's next tick at
19:24 UTC. The fixture is that run's own job record, read from the GitHub API.

The dead-man condition is now `failure() || cancelled()` in all three workflows, and the page
title says which of the two happened.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
FIXTURE = ROOT / "tests" / "fixtures" / "run_a_313_cancelled_job.json"
# workflow file -> the label its page carries
PIPELINE = {"collect.yml": "OnScript RUN A (collect)",
            "assemble.yml": "OnScript RUN B (assemble)",
            "post.yml": "OnScript RUN C post"}


def _steps(name: str) -> list[str]:
    text = (WORKFLOWS / name).read_text(encoding="utf-8")
    body = text[text.index("    steps:"):]
    return re.split(r"\n(?=      - )", body)[1:]


def _dead_man(name: str) -> str:
    found = [s for s in _steps(name) if re.match(r"\s+- name: Dead-man", s)]
    assert len(found) == 1, (name, len(found))
    return found[0]


def _condition(step: str) -> str:
    return re.search(r"(?m)^        if: (.+?)\s*$", step).group(1)


def _runs(condition: str, job_status: str) -> bool:
    """GitHub's status functions for one job status. Only the four functions and || && ( ) are
    understood; anything else is refused so an unreadable condition cannot pass by accident."""
    values = {"failure()": job_status == "failure", "cancelled()": job_status == "cancelled",
              "success()": job_status == "success", "always()": True}
    expression = condition.removeprefix("${{").removesuffix("}}").strip()
    for function, value in values.items():
        expression = expression.replace(function, str(value))
    expression = expression.replace("||", " or ").replace("&&", " and ")
    assert re.fullmatch(r"[ ()]*(?:(?:True|False|or|and)[ ()]*)+", expression), condition
    return bool(eval(expression, {"__builtins__": {}}))  # noqa: S307 - tokens checked above


def test_the_real_cancelled_run_skipped_its_dead_man():
    """Pinned history: what GitHub recorded for RUN A #313."""
    record = json.loads(FIXTURE.read_text(encoding="utf-8"))
    job = record["job"]
    assert record["run_number"] == 313 and job["conclusion"] == "cancelled"
    by_name = {step["name"]: step["conclusion"] for step in job["steps"]}
    assert by_name["Redact the release payload (Art. XIII, R-L)"] == "cancelled"
    dead_man = [name for name in by_name if name.startswith("Dead-man")]
    assert len(dead_man) == 1 and by_name[dead_man[0]] == "skipped"
    # The condition that run had explains the skip, and is not the condition the workflow has now.
    assert not _runs("failure()", job["conclusion"])
    assert _runs(_condition(_dead_man("collect.yml")), job["conclusion"])


def test_every_pipeline_dead_man_runs_for_a_cancel_and_a_failure_and_not_for_success():
    for name in PIPELINE:
        condition = _condition(_dead_man(name))
        assert _runs(condition, "cancelled"), (name, condition)
        assert _runs(condition, "failure"), (name, condition)
        assert not _runs(condition, "success"), (name, condition)


def test_the_dead_man_is_the_last_step_so_it_sees_every_step_before_it():
    for name in PIPELINE:
        assert re.match(r"\s+- name: Dead-man", _steps(name)[-1]), name


def test_the_page_is_told_the_job_status_and_not_handed_event_text():
    for name, label in PIPELINE.items():
        step = _dead_man(name)
        assert "JOB_STATUS: ${{ job.status }}" in step, name
        assert f'-H "Title: {label} ${{outcome}}"' in step, name
        assert "outcome=FAILED" in step and 'if [ "$JOB_STATUS" = "cancelled" ]; then outcome=CANCELLED; fi' in step
        assert "github.event" not in step, name
        assert "https://ntfy.sh/${NTFY_TOPIC}" in step, name


def _script(name: str) -> str:
    step = _dead_man(name)
    body = step[step.index("run: |") + len("run: |"):]
    body = re.sub(r"\$\{\{[^}]*\}\}", "x", body)       # the run URL parts; not under test
    return "\n".join(line[10:] if line.startswith(" " * 10) else line for line in body.splitlines())


def test_the_page_title_names_a_cancel_as_a_cancel():
    """Executes each workflow's own dead-man script with a fake curl. Needs bash on a POSIX host
    (the GitHub runner); skips loudly elsewhere."""
    bash = shutil.which("bash")
    if not bash or os.name == "nt":
        print("    SKIP dead-man script execution: needs bash on a POSIX host (runs in CI)")
        return
    with tempfile.TemporaryDirectory() as raw:
        directory = Path(raw)
        log = directory / "curl.log"
        fake = directory / "curl"
        fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@" >> "$CURL_LOG"\n', encoding="utf-8")
        fake.chmod(0o755)
        for name, label in PIPELINE.items():
            for status, word in (("cancelled", "CANCELLED"), ("failure", "FAILED")):
                log.write_text("", encoding="utf-8")
                env = {**os.environ, "PATH": f"{directory}{os.pathsep}{os.environ['PATH']}",
                       "CURL_LOG": str(log), "JOB_STATUS": status, "NTFY_TOPIC": "topic-for-test"}
                done = subprocess.run([bash, "-e", "-c", _script(name)], env=env,
                                      capture_output=True, text=True)
                assert done.returncode == 0, (name, status, done.stderr)
                sent = log.read_text(encoding="utf-8")
                assert f"Title: {label} {word}" in sent, (name, status, sent)
                assert "https://ntfy.sh/topic-for-test" in sent, (name, status)
