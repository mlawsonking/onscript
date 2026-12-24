"""Audit C: the incident ledger and the truthful heartbeat (scripts/ops/incident_ledger.py,
.github/workflows/watchdog.yml).

The production replay below is built from the real run history: the 27 watchdog runs between
2026-10-29 and 2026-11-11 that all failed at setup-python while the pipeline was down, each of which
sent a plain "healthy" heartbeat ping (gh run list --workflow watchdog.yml; gh run view <id> --log
shows "heartbeat sent" in every one). The timestamps are pinned history, copied as literals.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("incident_ledger", ROOT / "scripts" / "ops" / "incident_ledger.py")
ledger = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ledger)  # type: ignore[union-attr]

BOT = {"login": "github-actions[bot]"}
HUMAN = {"login": "a-maintainer"}

# Created-at (UTC) of the 27 failed watchdog runs, 2026-10-29 .. 2026-11-11 (pinned history).
NOVEMBER_FAILED_TICKS = [
    "2026-10-29T02:01", "2026-10-29T18:44", "2026-10-30T02:17", "2026-10-30T18:20",
    "2026-10-31T01:56", "2026-10-31T17:27", "2026-11-01T01:44", "2026-11-01T18:12",
    "2026-11-02T01:59", "2026-11-02T22:02", "2026-11-03T03:47", "2026-11-03T19:54",
    "2026-11-04T02:50", "2026-11-04T20:12", "2026-11-05T02:59", "2026-11-05T20:25",
    "2026-11-06T03:00", "2026-11-06T19:46", "2026-11-07T02:29", "2026-11-07T17:54",
    "2026-11-08T01:58", "2026-11-08T18:09", "2026-11-09T02:16", "2026-11-09T22:48",
    "2026-11-10T04:26", "2026-11-10T20:07", "2026-11-11T02:26",
]


def _t(s: str) -> datetime:
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


class FakeGitHub:
    def __init__(self):
        self.issues: list[dict] = []
        self.comments_by: dict[int, list[dict]] = {}
        self.now = None

    def incidents(self):
        return sorted([i for i in self.issues if i["title"].startswith(ledger.TITLE_PREFIX)],
                      key=lambda i: i["number"], reverse=True)

    def issue(self, number):
        return next(i for i in self.issues if i["number"] == number)

    def comments(self, number):
        return list(self.comments_by.get(number, []))

    def create(self, title, body):
        n = len(self.issues) + 1
        i = {"number": n, "title": title, "body": body, "state": "open", "closed_by": None,
             "html_url": f"https://github.com/o/r/issues/{n}", "created_at": ledger._iso(self.now)}
        self.issues.append(i)
        return i

    def comment(self, number, body, user=BOT):
        self.comments_by.setdefault(number, []).append({"body": body, "user": user})

    def close(self, number, by=BOT):
        i = self.issue(number)
        i["state"], i["closed_by"] = "closed", by


def _run(gh, v, now):
    gh.now = now
    pages = []
    out = ledger.run_ledger(v, gh, lambda t, b, p, c: pages.append((t, p, c)), now=now, run_url="run")
    return out, pages


FAIL_BROKEN = {"ok": False, "reasons": ["watchdog job failed"], "checks": ["watchdog_itself"]}
OK = {"ok": True, "reasons": [], "checks": []}


def _write(tmp: Path, payload) -> str:
    p = tmp / "r.json"
    p.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")
    return str(p)


def test_verdict_never_reads_a_broken_or_silent_probe_as_health():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        assert ledger.verdict("failure", None)["ok"] is False                     # the November shape
        assert ledger.verdict("success", None)["ok"] is False                     # no result file
        assert ledger.verdict("success", str(tmp / "absent.json"))["ok"] is False
        assert ledger.verdict("success", _write(tmp, "{not json"))["ok"] is False
        assert ledger.verdict("success", _write(tmp, {"findings": []}))["ok"] is False   # no alarm list
        assert ledger.verdict("cancelled", _write(tmp, {"alarms": []}))["ok"] is False
        alarmed = ledger.verdict("success", _write(tmp, {"alarms": [{"check": "collect_conclusion", "detail": "x"}]}))
        assert alarmed["ok"] is False and alarmed["checks"] == ["collect_conclusion"]
        assert ledger.verdict("success", _write(tmp, {"alarms": []}))["ok"] is True


def test_november_replay_pages_once_then_daily_instead_of_reporting_healthy_27_times():
    gh = FakeGitHub()
    actions, pages = [], []
    for tick in NOVEMBER_FAILED_TICKS:
        out, p = _run(gh, FAIL_BROKEN, _t(tick))
        actions.append(out["action"]); pages += p
    assert actions[0] == "opened" and len(gh.issues) == 1, "one incident, not 27"
    assert all(a in ("held", "repaged") for a in actions[1:])
    # 2026-10-29 .. 2026-11-11 spans 14 calendar days: one page on open plus about one a day after.
    assert 12 <= len(pages) <= 15, len(pages)
    stamps = [_t(t) for t in NOVEMBER_FAILED_TICKS]
    page_times = [stamps[i] for i, a in enumerate(actions) if a in ("opened", "repaged")]
    gaps = [(b - a).total_seconds() / 3600 for a, b in zip(page_times, page_times[1:])]
    assert max(gaps) <= 30, f"a gap of {max(gaps)}h between pages: an unacknowledged incident went quiet"
    assert min(gaps) >= ledger.DAILY_REPEAT_HOURS, "paged more than once a day for the same failure"
    assert all(p[1] == "high" for p in pages)
    # The recovery tick on 2026-11-11 (first green watchdog run 19:56 UTC) closes it and says so.
    out, p = _run(gh, OK, _t("2026-11-11T19:56"))
    assert out["action"] == "recovered" and gh.issues[0]["state"] == "closed"
    assert [x[1] for x in p] == ["low"]


def test_acknowledging_by_closing_silences_pages_but_not_the_failure():
    gh = FakeGitHub()
    _run(gh, FAIL_BROKEN, _t("2026-11-01T00:00"))
    gh.close(1, by=HUMAN)
    for h in (25, 50, 75):
        out, p = _run(gh, FAIL_BROKEN, _t("2026-11-01T00:00") + timedelta(hours=h))
        assert out == {"action": "acknowledged", "verdict": "fail", "issue": 1} and p == []
    out, p = _run(gh, OK, _t("2026-11-05T00:00"))
    assert out["action"] == "recovered" and len(p) == 1
    out, p = _run(gh, FAIL_BROKEN, _t("2026-11-06T00:00"))
    assert out["action"] == "opened" and out["issue"] == 2, "a new failure after recovery is a new incident"


def test_a_newly_failing_check_pages_at_once_even_inside_the_daily_window():
    gh = FakeGitHub()
    _run(gh, {"ok": False, "reasons": ["a"], "checks": ["collect_conclusion"]}, _t("2026-11-01T00:00"))
    out, p = _run(gh, {"ok": False, "reasons": ["a"], "checks": ["collect_conclusion"]}, _t("2026-11-01T10:00"))
    assert out["action"] == "held" and p == []
    out, p = _run(gh, {"ok": False, "reasons": ["a", "b"], "checks": ["collect_conclusion", "domain_health"]},
                  _t("2026-11-01T12:00"))
    assert out["action"] == "repaged" and "domain_health" in out["why"] and len(p) == 1


def _fail(*checks):
    return {"ok": False, "reasons": list(checks), "checks": sorted(checks)}


def test_an_acknowledged_incident_does_not_mute_a_different_failure():
    """Audit D: closing the roster warning silenced a dead collect, a hijacked domain and a broken
    watchdog, because the acknowledgement was read before the failing checks were compared."""
    gh, start = FakeGitHub(), _t("2027-01-03T13:00")
    _run(gh, _fail("roster_horizon"), start)
    gh.close(1, by=HUMAN)
    out, p = _run(gh, _fail("roster_horizon"), start + timedelta(hours=10))
    assert out["action"] == "acknowledged" and p == []
    out, p = _run(gh, _fail("roster_horizon", "collect_conclusion"), start + timedelta(hours=24))
    assert (out["action"], out["issue"], len(p)) == ("opened", 2, 1)
    gh.close(2, by=HUMAN)
    out, p = _run(gh, _fail("roster_horizon", "collect_conclusion"), start + timedelta(hours=34))
    assert out["action"] == "acknowledged" and p == []
    # collect recovers, then fails again while the roster warning still stands: new, so it pages
    assert _run(gh, _fail("roster_horizon"), start + timedelta(hours=48))[1] == []
    out, p = _run(gh, _fail("roster_horizon", "collect_conclusion"), start + timedelta(hours=58))
    assert (out["action"], out["issue"], len(p)) == ("opened", 3, 1)


def test_a_fault_between_its_page_days_is_not_reported_as_recovered():
    from pipeline import config, watchdog
    limit, gh, seen = config.NOMENCLATURE_INDEX_MAX_AGE_DAYS, FakeGitHub(), []
    for age in (limit + 1, limit + 2, limit + 8, 0):
        found = watchdog.check_nomenclature_index("2026-12-24", {"index_version": "v", "age_days": age})
        with tempfile.TemporaryDirectory() as d:
            v = ledger.verdict("success", _write(Path(d), {
                "findings": found, "alarms": [f for f in found if f["level"] == watchdog._ALARM]}))
        out, p = _run(gh, v, _t("2026-12-01T00:00") + timedelta(days=age or 60))
        seen.append((out["action"], len(p)))
    assert seen == [("opened", 1), ("standing", 0), ("repaged", 1), ("recovered", 1)]


def test_a_carried_fault_does_not_hide_that_another_one_ended():
    """Second check of audit D: the acknowledged collect failure ended on a day the roster warning did
    not page, nothing recorded that, and its return was read as already acknowledged."""
    gh, start = FakeGitHub(), _t("2026-12-20T13:00")
    carried = {"ok": True, "reasons": [], "checks": [], "carried": ["roster_horizon"]}
    _run(gh, _fail("roster_horizon", "collect_conclusion"), start)
    gh.close(1, by=HUMAN)
    assert _run(gh, carried, start + timedelta(hours=10))[0]["action"] == "standing"
    out, p = _run(gh, dict(_fail("collect_conclusion"), carried=["roster_horizon"]), start + timedelta(hours=24))
    assert (out["action"], out["issue"], len(p)) == ("opened", 2, 1)
    # and the warning that kept standing is not news on its next page day
    gh.close(2, by=HUMAN)
    out, p = _run(gh, _fail("collect_conclusion", "roster_horizon"), start + timedelta(hours=34))
    assert out["action"] == "acknowledged" and p == []


def test_acknowledging_the_roster_warning_does_not_mute_its_expiry():
    from pipeline import denominators, watchdog
    gh, seen = FakeGitHub(), []
    horizon = datetime.fromisoformat(denominators.roster_horizon(denominators.load_roster()))
    for left in (7, 3, -1, -2):
        day = (horizon - timedelta(days=left)).date().isoformat()
        found = watchdog.check_roster_horizon(day)
        with tempfile.TemporaryDirectory() as d:
            v = ledger.verdict("success", _write(Path(d), {
                "findings": found, "alarms": [f for f in found if f["level"] == watchdog._ALARM]}))
        out, p = _run(gh, v, _t(day + "T13:00"))
        seen.append((v["checks"], out["action"], len(p)))
        gh.close(len(gh.issues), by=HUMAN)
    assert [s[1:] for s in seen] == [("opened", 1), ("acknowledged", 0), ("opened", 1), ("acknowledged", 0)], seen


def test_a_closed_issue_whose_page_was_lost_still_pages_for_something_else():
    gh = FakeGitHub()
    gh.now = _t("2026-11-01T00:00")
    ledger.run_ledger(FAIL_BROKEN, gh, lambda *a: {"sent": False}, now=gh.now, run_url="run")
    gh.close(1, by=HUMAN)
    assert _run(gh, FAIL_BROKEN, _t("2026-11-01T10:00"))[0]["action"] == "acknowledged"
    out, p = _run(gh, _fail("domain_health"), _t("2026-11-01T20:00"))
    assert out["action"] == "opened" and len(p) == 1


def test_a_page_that_was_not_delivered_is_sent_again_on_the_next_tick():
    gh = FakeGitHub()
    gh.now = _t("2026-11-01T00:00")
    ledger.run_ledger(FAIL_BROKEN, gh, lambda *a: {"sent": False, "reason": "outage"}, now=gh.now, run_url="run")
    out, p = _run(gh, FAIL_BROKEN, _t("2026-11-01T10:00"))
    assert out["action"] == "repaged" and len(p) == 1 and len(gh.issues) == 1
    assert _run(gh, FAIL_BROKEN, _t("2026-11-01T20:00"))[0]["action"] == "held"


def test_only_the_workflow_can_write_ledger_records_or_close_as_recovered():
    gh = FakeGitHub()
    _run(gh, FAIL_BROKEN, _t("2026-11-01T00:00"))
    # A stranger on a public repo forges a "recovered" record and a fresh "paged" record.
    gh.comment(1, ledger._marker({"kind": "recovered", "at": "2026-11-01T01:00:00Z"}), user={"login": "stranger"})
    gh.comment(1, ledger._marker({"kind": "paged", "at": "2026-11-01T23:00:00Z", "checks": ["watchdog_itself"]}),
               user={"login": "stranger"})
    out, p = _run(gh, FAIL_BROKEN, _t("2026-11-02T00:00"))
    assert out["action"] == "repaged" and len(p) == 1, "forged records must not hold or end the incident"
    # Closed by the workflow itself without a recovered record is not an acknowledgement.
    gh.close(1, by=BOT)
    out, p = _run(gh, FAIL_BROKEN, _t("2026-11-03T00:00"))
    assert out["action"] == "repaged"


def test_ok_with_no_incident_does_nothing():
    gh = FakeGitHub()
    assert _run(gh, OK, _t("2026-11-01T00:00")) == ({"action": "none", "verdict": "ok"}, [])


def test_the_ledger_needs_nothing_but_the_standard_library():
    src = (ROOT / "scripts" / "ops" / "incident_ledger.py").read_text(encoding="utf-8")
    assert "from pipeline" not in src and "import pipeline" not in src, (
        "the ledger must run when the probe's Python setup is what broke")
    # The ledger runs in its own workflow since 2026-12-23 (watchdog.yml holds no write permission).
    wf = (ROOT / ".github" / "workflows" / "incident-ledger.yml").read_text(encoding="utf-8")
    assert "python3 scripts/ops/incident_ledger.py" in wf
    assert "issues: write" in wf
    assert "uses: actions/setup-python" not in wf, "the ledger must not depend on the step that broke in November"


def _heartbeat_script() -> str:
    text = (ROOT / ".github" / "workflows" / "watchdog.yml").read_text(encoding="utf-8")
    start = text.index("- name: External heartbeat")
    block = text[start:text.index("\n      - name:", start + 1)]
    body = block[block.index("run: |") + len("run: |"):]
    return "\n".join(line[10:] if line.startswith(" " * 10) else line for line in body.splitlines())


def test_heartbeat_step_pings_the_failure_endpoint_in_the_november_shape():
    """Executes the workflow's own heartbeat script with a fake curl. Needs bash and jq (both on
    the GitHub runner image); skips loudly where they are missing."""
    bash, jq = shutil.which("bash"), shutil.which("jq")
    if not bash or not jq or os.name == "nt":
        print("    SKIP heartbeat script execution: needs bash and jq on a POSIX host (runs in CI)")
        return
    script = _heartbeat_script()
    cases = [("failure", None, "/fail"), ("success", None, "/fail"),
             ("success", {"alarms": [{"check": "collect_conclusion"}]}, "/fail"),
             ("success", {"alarms": []}, "")]
    for status, result, suffix in cases:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            fake = tmp / "bin"; fake.mkdir()
            (fake / "curl").write_text('#!/bin/sh\nfor a in "$@"; do last="$a"; done\necho "$last" > "$CURL_LOG"\n')
            (fake / "curl").chmod(0o755)
            if result is not None:
                (tmp / "watchdog-result.json").write_text(json.dumps(result))
            env = dict(os.environ, PATH=f"{fake}:{os.environ['PATH']}", RUNNER_TEMP=str(tmp),
                       JOB_STATUS=status, HEALTHCHECK_PING_URL="https://hc.example/ping/abc",
                       CURL_LOG=str(tmp / "curl.log"))
            subprocess.run([bash, "-e", "-c", script], env=env, check=True, capture_output=True)
            assert (tmp / "curl.log").read_text().strip() == "https://hc.example/ping/abc" + suffix, (status, result)
