"""The incident ledger as its own workflow, and platform notices as advisories (2026-12-23).

Audit C put the incident ledger inside watchdog.yml, which needed `issues: write` there. Main had
meanwhile given the watchdog a notices probe and a test that the workflow holds no write permission.
Both are kept: the ledger runs in incident-ledger.yml after every watchdog run, and the probe hands
it a result whose alarms are failures only, paging each new platform notice itself, once.
"""
from __future__ import annotations

import importlib.util
import io
import json
import re
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline import ops, watchdog  # noqa: E402

WORKFLOWS = ROOT / ".github" / "workflows"
RUNS = json.loads((ROOT / "tests" / "fixtures" / "github_run_annotations.json")
                  .read_text(encoding="utf-8"))["runs"]
UBUNTU = "The ubuntu-latest label will migrate to Ubuntu 26 beginning October 19, 2026."


def _ledger_module():
    spec = importlib.util.spec_from_file_location(
        "incident_ledger_split", ROOT / "scripts" / "ops" / "incident_ledger.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _tick(directory: Path, outcome: dict, *, delivered: bool, extra=()):
    """One probe run as the workflow runs it. Returns (pages sent, result file contents)."""
    saved = ops.ntfy, watchdog.fetch_notices
    pages = []
    result = directory / "watchdog-result.json"
    command = ["--probe-notices", "--paged-notices", str(directory / "paged.json"),
               "--page-notices-directly", "--no-notify", "--result-json", str(result),
               "--now", "2026-10-10T23:30:00Z", *extra]
    try:
        watchdog.fetch_notices = lambda _repo, _now: outcome
        ops.ntfy = lambda title, body, priority="": pages.append((title, body)) or {"sent": delivered}
        with redirect_stdout(io.StringIO()):
            assert watchdog.main(command) == 0
    finally:
        ops.ntfy, watchdog.fetch_notices = saved
    return pages, json.loads(result.read_text(encoding="utf-8"))


def _outcome():
    from tests.test_watchdog_notices import _found
    return _found(RUNS[:1])


def test_a_new_notice_pages_once_and_is_not_an_incident():
    outcome = _outcome()
    assert outcome["notices"], "the fixture run carries platform notices"
    with tempfile.TemporaryDirectory() as raw:
        directory = Path(raw)
        pages, result = _tick(directory, outcome, delivered=True)
        # The probe paged the notices itself although --no-notify silences failure pages.
        assert len(pages) == 1 and "platform notice" in pages[0][0] and UBUNTU in pages[0][1]
        assert result["advisories"] and all(a["check"] == "runner_notice" for a in result["advisories"])
        assert not [a for a in result["alarms"] if a["check"] == "runner_notice"]
        assert len(watchdog.load_paged_notices(directory / "paged.json")) == len(result["advisories"])
        # The next tick does not page them again and hands over no advisory.
        pages, result = _tick(directory, outcome, delivered=True)
        assert not [p for p in pages if "platform notice" in p[0]]
        assert result["advisories"] == []


def test_a_notice_page_that_did_not_leave_is_tried_again():
    outcome = _outcome()
    with tempfile.TemporaryDirectory() as raw:
        directory = Path(raw)
        _tick(directory, outcome, delivered=False)
        assert watchdog.load_paged_notices(directory / "paged.json") == {}
        pages, result = _tick(directory, outcome, delivered=True)
        assert len(pages) == 1 and result["advisories"]


def test_the_ledger_sees_failures_and_never_a_notice():
    """A notice alone is a healthy verdict for the ledger and the heartbeat; a failure beside a
    notice is a failed verdict that names the failure only."""
    ledger = _ledger_module()
    outcome = _outcome()
    with tempfile.TemporaryDirectory() as raw:
        directory = Path(raw)
        _pages, result = _tick(directory, outcome, delivered=True)
        failures = [a["check"] for a in result["alarms"]]
        verdict = ledger.verdict("success", str(directory / "watchdog-result.json"))
        assert "runner_notice" not in verdict["checks"]
        assert verdict["ok"] == (not failures) == result["ok"]
        assert sorted(set(failures)) == verdict["checks"]
    # A failure and a notice together: built directly, so the case does not depend on the live tree.
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "watchdog-result.json"
        path.write_text(json.dumps({"alarms": [{"check": "collect_runs", "detail": "RUN A cancelled"}],
                                    "advisories": [{"check": "runner_notice", "detail": UBUNTU}]}),
                        encoding="utf-8")
        verdict = ledger.verdict("success", str(path))
        assert verdict == {"ok": False, "reasons": ["RUN A cancelled"], "checks": ["collect_runs"]}


def test_without_the_flag_a_notice_is_still_an_alarm():
    """The flag is the only thing that changes behaviour; main's rule is the default."""
    outcome = _outcome()
    saved = ops.ntfy, watchdog.fetch_notices
    with tempfile.TemporaryDirectory() as raw:
        result = Path(raw) / "result.json"
        try:
            watchdog.fetch_notices = lambda _repo, _now: outcome
            ops.ntfy = lambda title, body, priority="": {"sent": True}
            with redirect_stdout(io.StringIO()):
                watchdog.main(["--probe-notices", "--result-json", str(result),
                               "--now", "2026-10-10T23:30:00Z"])
        finally:
            ops.ntfy, watchdog.fetch_notices = saved
        handed = json.loads(result.read_text(encoding="utf-8"))
        assert "advisories" not in handed
        assert [a for a in handed["alarms"] if a["check"] == "runner_notice"]


def test_the_watchdog_workflow_holds_no_write_permission_and_hands_over_its_result():
    text = (WORKFLOWS / "watchdog.yml").read_text(encoding="utf-8")
    assert ": write" not in text
    assert "--page-notices-directly" in text and "--no-notify --result-json" in text
    start = text.index("- name: Hand the probe's result")
    step = text[start:text.index("\n      - name:", start + 1)]
    assert "if: always()" in step and "continue-on-error: true" in step
    assert "name: watchdog-result\n" in step and "/watchdog-result.json" in step
    # It runs after the probe and never displaces the notices record main's test reads first.
    assert text.index("- name: Keep the record") < start < text.index("- name: External heartbeat")


def test_the_ledger_workflow_reads_that_result_and_holds_one_write_permission():
    text = (WORKFLOWS / "incident-ledger.yml").read_text(encoding="utf-8")
    watchdog_name = re.search(r"(?m)^name: (.+)$", (WORKFLOWS / "watchdog.yml")
                              .read_text(encoding="utf-8")).group(1).strip()
    # The filter can only match the display name, so the name must be the watchdog's own, and the
    # stable identity (the path, on main) is asserted inside the job before anything else runs.
    assert f'workflows: ["{watchdog_name}"]' in text and "types: [completed]" in text
    assert 'if [ "$TRIGGER_PATH" != ".github/workflows/watchdog.yml" ]' in text
    assert 'if [ "$TRIGGER_BRANCH" != "main" ]' in text
    assert text.index("- name: Assert the trigger") < text.index("actions/checkout")
    assert re.findall(r"(?m)^  (\w+): write\b", text) == ["issues"]
    assert re.search(r"(?m)^  actions: read\b", text) and re.search(r"(?m)^  contents: read\b", text)
    # The artifact name and file are the ones the watchdog uploads, from the triggering run only.
    assert 'select(.name == "watchdog-result"' in text
    assert "actions/runs/${WATCHDOG_RUN_ID}/artifacts" in text
    assert '--result-json "${RUNNER_TEMP}/result/watchdog-result.json"' in text
    # Nothing from the triggering event is pasted into a shell.
    for block in re.findall(r"run: \|\n((?:          .*\n|\n)+)", text):
        assert "github.event" not in block, block
    assert "ACTIVATION" in text and "default branch" in text
    dead_man = text[text.index("- name: Dead-man"):]
    assert "if: failure() || cancelled()" in dead_man
