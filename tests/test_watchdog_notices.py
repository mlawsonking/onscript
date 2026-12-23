"""The watchdog reads GitHub's own warnings about our runs, and pages once for each.

GitHub wrote "The ubuntu-latest label will migrate to Ubuntu 26" onto this project's runs from
2026-09-17/18. On 2026-10-28 the label moved and every workflow failed at setup for two weeks. The
notice had been on every run for 41 days and nothing read it. The fixture is the real annotations.
"""
from __future__ import annotations

import io
import json
import re
import tempfile
import urllib.error
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

from pipeline import ops, watchdog

ROOT = Path(__file__).resolve().parents[1]
RUNS = json.loads((ROOT / "tests" / "fixtures" / "github_run_annotations.json")
                  .read_text(encoding="utf-8"))["runs"]
NOW = datetime(2026, 10, 10, 23, 30, tzinfo=timezone.utc)
UBUNTU = "The ubuntu-latest label will migrate to Ubuntu 26 beginning October 19, 2026."


def _api(runs):
    """The three endpoints fetch_notices reads, answered from the fixture."""
    calls = []

    def get(path):
        calls.append(path)
        if "/actions/runs?" in path:
            return {"workflow_runs": runs}
        found = re.search(r"/actions/runs/(\d+)/jobs", path)
        if found:
            return {"jobs": next(run["jobs"] for run in runs if run["id"] == int(found.group(1)))}
        found = re.search(r"/check-runs/(\d+)/annotations", path)
        return next(job["annotations"] for run in runs for job in run["jobs"]
                    if job["id"] == int(found.group(1)))

    get.calls = calls
    return get


def _found(runs, **kwargs):
    return watchdog.fetch_notices("o/r", NOW, get=_api(runs), **kwargs)


def _levels(findings):
    return [(finding["check"], finding["level"]) for finding in findings]


def test_the_ubuntu_notice_would_have_paged_in_october():
    """THE ANCHOR: the runs of 2026-10-10, all green, eighteen days before the outage."""
    findings = watchdog.check_notices(_found(RUNS[:2]), {})
    paged = [finding["detail"] for finding in findings if finding["level"] == "alarm"]
    assert any(UBUNTU in detail and "collect.yml, watchdog.yml" in detail for detail in paged), paged
    assert any("Node.js 20 is deprecated" in detail for detail in paged), paged
    assert len(paged) == 2, "one page per notice, not one per workflow that shows it"


def test_a_notice_already_paged_is_reported_and_not_paged_again():
    outcome = _found(RUNS[:2])
    first = [f for f in watchdog.check_notices(outcome, {}) if f["level"] == "alarm"]
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "paged.json"
        watchdog.save_paged_notices(path, {}, first, NOW)
        paged = watchdog.load_paged_notices(path)
    second = watchdog.check_notices(outcome, paged)
    assert _levels(second) == [("runner_notice", "note")] * 2, second
    assert all("paged 2026-10-10" in finding["detail"] for finding in second)


def test_one_deprecation_has_one_identity_whatever_actions_it_lists():
    texts = {watchdog._notice_text(a) for run in RUNS for job in run["jobs"] for a in job["annotations"]
             if a["message"].startswith("Node.js 20")}
    assert len(texts) > 1, "the fixture must hold the same notice with different action lists"
    assert len({watchdog.notice_key(text) for text in texts}) == 1
    assert watchdog.notice_key("Node.js 24 is deprecated.") != watchdog.notice_key("Node.js 20 is deprecated.")


def test_the_watchdogs_own_alarm_is_not_read_back_as_news():
    """Its alarms are annotations on its own run. Reading them back would page about the page."""
    own = [a for a in RUNS[3]["jobs"][0]["annotations"] if a["message"].startswith("watchdog ")]
    assert own and not any(watchdog.is_platform_notice(a) for a in own)
    echo = {"message": f"watchdog runner_notice: new platform notice on collect.yml: {UBUNTU}"}
    assert not watchdog.is_platform_notice(echo)


def test_an_ordinary_failure_is_left_to_the_probes_that_judge_failures():
    failure = next(a for a in RUNS[2]["jobs"][0]["annotations"] if a["annotation_level"] == "failure")
    assert "was not found for Ubuntu 26.04" in failure["message"]
    assert not watchdog.is_platform_notice(failure)
    assert not watchdog.is_platform_notice({"message": "Process completed with exit code 1."})


def test_the_wordings_github_has_used_before_all_match():
    for text in ("The `set-output` command is deprecated and will be disabled soon.",
                 "The macOS-12 environment is deprecated, consider switching to macOS-13.",
                 "The Ubuntu 20.04 Actions runner image will begin deprecation on 2025-02-01.",
                 "Scheduled brownouts will temporarily fail jobs using this image.",
                 "This version of the action is no longer supported.",
                 "The windows-2019 runner image will be removed on 2025-06-30."):
        assert watchdog.is_platform_notice({"message": text}), text


def test_no_annotation_we_write_ourselves_looks_like_a_platform_notice():
    ours = []
    for folder in ("pipeline", "scripts", ".github"):
        for path in (ROOT / folder).rglob("*"):
            if path.suffix in (".py", ".yml"):
                ours += re.findall(r"::(?:warning|error|notice)::(.*)", path.read_text(encoding="utf-8"))
    assert len(ours) > 15, "the scan lost its subject"
    assert not [text for text in ours if watchdog.is_platform_notice({"message": text})]


def test_a_pull_request_cannot_write_a_page():
    forged = json.loads(json.dumps(RUNS[0]))
    forged["event"] = "pull_request"
    outcome = _found([forged])
    assert outcome == {"class": "ok", "runs": 0, "notices": {}}


def test_a_message_is_one_line_so_it_cannot_carry_a_workflow_command():
    row = json.loads(json.dumps(RUNS[0]))
    row["jobs"][0]["annotations"][1]["message"] = "Something is deprecated.\n::stop-commands::x"
    findings = watchdog.check_notices(_found([row]), {})
    assert not any("\n" in finding["detail"] for finding in findings)


def test_trouble_reaching_github_is_a_note_and_a_refusal_pages_once():
    def fails(error):
        def get(_path):
            raise error
        return watchdog.fetch_notices("o/r", NOW, get=get)

    def http(code):
        return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(b""))

    for error in (urllib.error.URLError("down"), TimeoutError(), http(500), KeyError("workflow_runs")):
        assert _levels(watchdog.check_notices(fails(error), {})) == [("runner_notices", "note")]
    refused = fails(http(403))
    first = watchdog.check_notices(refused, {})
    assert _levels(first) == [("runner_notice", "alarm")] and "checks: read" in first[0]["detail"]
    paged = {first[0]["evidence"]["notice"]: {"paged_at": "2026-10-10"}}
    assert _levels(watchdog.check_notices(refused, paged)) == [("runner_notice", "note")]


def test_a_probe_that_did_not_run_claims_nothing():
    assert _levels(watchdog.check_notices(None)) == [("runner_notices", "note")]
    assert _levels(watchdog.check_notices({"class": "ok", "runs": 9, "notices": {}})) == [
        ("runner_notices", "ok")]


def test_an_unreadable_record_pages_again_instead_of_staying_quiet():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "paged.json"
        assert watchdog.load_paged_notices(path) == {} == watchdog.load_paged_notices(None)
        for body in ("", "{", "[]", "null", '{"paged": 3}', '{"paged": {"a": "b"}}'):
            path.write_text(body, encoding="utf-8")
            assert watchdog.load_paged_notices(path) == {}, body


def test_only_a_page_that_left_is_recorded():
    """End to end through main(): an ntfy outage must not use up the one page a notice gets."""
    saved = ops.ntfy, watchdog.fetch_notices
    outcome = _found(RUNS[:1])
    sent = []
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "paged.json"
        command = ["--probe-notices", "--paged-notices", str(path), "--now", "2026-10-10T23:30:00Z"]
        try:
            watchdog.fetch_notices = lambda _repo, _now: outcome
            for delivered, expected in ((False, 0), (True, 2)):
                ops.ntfy = lambda title, body, priority="": sent.append(body) or {"sent": delivered}
                with redirect_stdout(io.StringIO()):
                    assert watchdog.main(command) == 0
                assert len(watchdog.load_paged_notices(path)) == expected
            with redirect_stdout(io.StringIO()):
                watchdog.main(command)
        finally:
            ops.ntfy, watchdog.fetch_notices = saved
    assert UBUNTU in sent[0] and UBUNTU in sent[1]
    assert len(sent) == 2 or UBUNTU not in sent[2], "the third tick must not repeat the notice"


def test_the_workflow_runs_the_probe_with_the_permission_it_needs():
    text = (ROOT / ".github" / "workflows" / "watchdog.yml").read_text(encoding="utf-8")
    assert re.search(r"(?m)^  checks: read\b", text) and re.search(r"(?m)^  actions: read\b", text)
    assert "--probe-notices --paged-notices" in text and ": write" not in text
    keep = text[text.index("- name: Keep the record"):text.index("retention-days")]
    assert "if: always()" in keep and "continue-on-error: true" in keep
    # The two halves of the record name the same artifact and the same file.
    assert "name=watchdog-notices&" in text and "name: watchdog-notices\n" in keep
    assert text.count("/notices/watchdog-notices.json") == 2
    fetch = text[text.index("- name: Fetch the record"):text.index("--probe-notices (")]
    assert 'head_branch == "main"' in fetch and "head_repository_id == .workflow_run.repository_id" in fetch
