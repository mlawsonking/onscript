"""Incident ledger: one page when something breaks, again every day until a person acknowledges it.

Audit C (2026-12-22). Since 2026-12-23 it runs in its own workflow, incident-ledger.yml, after
EVERY completed run of watchdog.yml whatever its conclusion, and judges that run as a whole. It
left the watchdog job because it needs an issues permission and that workflow holds no write
permission. The watchdog run's conclusion is passed as --job-status, and the probe's result
arrives as that run's `watchdog-result` artifact.

  verdict FAIL  if the watchdog run did not succeed (the job status is not success), or
                the probe's result file is missing or unreadable, or the probe reported alarms;
  verdict OK    only when the probe completed and reported zero alarms.

WHY. From 2026-10-29 to 2026-11-11 every pipeline run and every watchdog run failed (setup-python
could not find 3.12.10 on the runner image). The watchdog's in-job dead-man paged once per tick into
ntfy, where a page is a single message with no memory and no acknowledgement, and the external
heartbeat, wired `if: always()` to a plain ping, told the outside monitor the watchdog was healthy
27 times in a row. Nothing kept the incident open, so nothing escalated and nothing recorded whether
anyone had seen it.

STATE lives in GitHub issues on this repository, opened by the workflow's own token, titled with
TITLE_PREFIX. The repository is public, so the issue says only what the public run logs already say.

  FAIL, no open incident     -> open an issue, page now (priority high).
  FAIL, open incident        -> page again when the last page is DAILY_REPEAT_HOURS old, or at once
                                when a check that was not failing at the last page starts failing.
  FAIL, incident closed by a person (not the workflow) and not yet recovered
                             -> ACKNOWLEDGED: no page for the checks that were failing then. The
                                heartbeat still reports failure. A check that starts failing
                                afterwards is a NEW incident: a new issue, and a page at once.
  OK, but a check from the incident is `carried` (the fault stands, today is not one of its page
      days)                  -> hold: neither a page nor a "recovered".
  OK,   incident not yet recovered
                             -> comment "recovered", close it if open, page once (priority low).

ACKNOWLEDGE = close the incident issue. Every page carries the issue as its click target and as an
"Acknowledge" button, so on a phone it is: tap the notification, tap "Close issue". Only people with
write access to the repository can close it, so a stranger cannot silence the pager.

Stdlib only and no import from `pipeline`, so it still runs when the probe's Python setup is what
broke (the November failure mode): the runner's system python3 is enough.

A page is recorded only after it was delivered, so one that ntfy refused is sent again on the next
tick instead of being counted as seen.

One pager for failures: with the ledger active the probe runs with --no-notify. The watchdog's
own dead-man still fires when that job fails, so a failed watchdog may page twice (accepted in
the Audit C review). A new platform notice is not an incident: the probe pages it itself, once
(--page-notices-directly), and it reaches this script under `advisories`, which verdict() does
not read.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone

TITLE_PREFIX = "[watchdog incident]"
MARKER = "<!-- incident-ledger:"
# Derivation: the watchdog ticks at 13:00 and 23:00 UTC (10h and 14h apart) and GitHub starts crons
# up to ~90 min late. 20h guarantees one page per calendar day at the same tick without a second
# page on the other tick, and never lets two days pass silently (worst case 24h + drift).
DAILY_REPEAT_HOURS = 20.0
BOT_LOGINS = {"github-actions[bot]", "github-actions"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------------------------------------
# Verdict
# ---------------------------------------------------------------------------------------------
def verdict(job_status: str, result_path: str | None) -> dict:
    """Judge the run. A probe that could not report is a failure, never health."""
    reasons: list[str] = []
    checks: list[str] = []
    carried: list[str] = []
    if job_status != "success":
        reasons.append(f"the watchdog job itself did not complete (job status '{job_status}'): the "
                       f"pipeline is UNWATCHED until it is fixed")
        checks.append("watchdog_itself")
    result = None
    if not result_path or not os.path.exists(result_path):
        if job_status == "success":
            reasons.append("the probe left no result file, so health cannot be judged")
        checks.append("probe_result_missing")
    else:
        try:
            with open(result_path, encoding="utf-8") as fh:
                result = json.load(fh)
        except (OSError, ValueError) as e:
            reasons.append(f"the probe's result file is unreadable ({type(e).__name__})")
            checks.append("probe_result_unreadable")
    if isinstance(result, dict):
        alarms = result.get("alarms")
        if not isinstance(alarms, list):
            reasons.append("the probe's result has no alarm list")
            checks.append("probe_result_malformed")
        else:
            for a in alarms:
                reasons.append(str(a.get("detail") or a.get("check") or "alarm"))
                # A worse stage of one fault is its own check, so acknowledging the warning does not
                # mute the thing it warned about.
                stage = (a.get("evidence") or {}).get("stage")
                checks.append(str(a.get("check") or "alarm") + (f":{stage}" if stage else ""))
        for f in result.get("findings") or []:
            if isinstance(f, dict) and (f.get("evidence") or {}).get("carried"):
                carried.append(str(f.get("check")))
    out = {"ok": not reasons, "reasons": reasons, "checks": sorted(set(checks))}
    if carried:
        out["carried"] = sorted(set(carried))
    return out


# ---------------------------------------------------------------------------------------------
# GitHub and ntfy access (injected in tests)
# ---------------------------------------------------------------------------------------------
class GitHub:
    def __init__(self, repo: str):
        self.repo = repo

    def _api(self, path: str, method: str = "GET", fields: dict | None = None):
        cmd = ["gh", "api", "-X", method, f"repos/{self.repo}/{path}"]
        payload = None
        if fields is not None:
            cmd += ["--input", "-"]
            payload = json.dumps(fields)
        out = subprocess.run(cmd, input=payload, capture_output=True, text=True, check=True)
        return json.loads(out.stdout) if out.stdout.strip() else None

    def incidents(self) -> list[dict]:
        issues = self._api("issues?state=all&creator=github-actions%5Bbot%5D&per_page=50&sort=created&direction=desc") or []
        return [i for i in issues if str(i.get("title", "")).startswith(TITLE_PREFIX) and "pull_request" not in i]

    def issue(self, number: int) -> dict:
        return self._api(f"issues/{number}")

    def comments(self, number: int) -> list[dict]:
        return self._api(f"issues/{number}/comments?per_page=100") or []

    def create(self, title: str, body: str) -> dict:
        return self._api("issues", "POST", {"title": title, "body": body})

    def comment(self, number: int, body: str) -> None:
        self._api(f"issues/{number}/comments", "POST", {"body": body})

    def close(self, number: int) -> None:
        self._api(f"issues/{number}", "PATCH", {"state": "closed", "state_reason": "completed"})


def ntfy_send(topic: str | None, title: str, body: str, *, priority: str, click: str | None) -> dict:
    if not topic:
        print(f"[ntfy:{priority}] {title}\n{body}")
        return {"sent": False, "reason": "NTFY_TOPIC unset"}
    headers = {"Title": title.encode("ascii", "replace").decode(), "Priority": priority,
               "Tags": "rotating_light" if priority in ("high", "urgent") else "white_check_mark"}
    if click:
        headers["Click"] = click
        headers["Actions"] = f"view, Acknowledge, {click}, clear=true"
    req = urllib.request.Request(f"https://ntfy.sh/{topic}", data=body.encode("utf-8"),
                                 headers=headers, method="POST")
    try:
        urllib.request.urlopen(req, timeout=15)
        return {"sent": True}
    except Exception as e:  # noqa: BLE001 - reported, and the step fails below so the fallback pages
        return {"sent": False, "reason": f"{type(e).__name__}: {e}"}


# ---------------------------------------------------------------------------------------------
# The ledger
# ---------------------------------------------------------------------------------------------
def _records(comments: list[dict]) -> list[dict]:
    out = []
    for c in comments:
        body = str(c.get("body") or "")
        i = body.find(MARKER)
        if i < 0 or str((c.get("user") or {}).get("login")) not in BOT_LOGINS:
            continue  # only the workflow's own records count; anyone can comment on a public issue
        j = body.find("-->", i)
        try:
            out.append(json.loads(body[i + len(MARKER):j].strip()))
        except ValueError:
            continue
    return out


def _last_checks(records: list[dict]) -> set:
    return next((set(r["checks"]) for r in reversed(records) if r.get("checks")), set())


def _marker(rec: dict) -> str:
    return f"{MARKER} {json.dumps(rec, sort_keys=True)} -->"


def run_ledger(v: dict, gh, page, *, now: datetime, run_url: str) -> dict:
    """Apply one verdict. `page(title, body, priority, click)` sends and returns ntfy_send's result
    (None counts as sent); returns what was done."""
    def delivered(*message) -> bool:
        result = page(*message)
        return result is None or bool(result.get("sent"))

    incidents = gh.incidents()
    latest = incidents[0] if incidents else None
    state = None
    if latest is not None:
        number = latest["number"]
        recs = _records(gh.comments(number))
        recovered = any(r.get("kind") == "recovered" for r in recs)
        if not recovered:
            full = gh.issue(number)
            closed_by = str(((full.get("closed_by") or {}).get("login")) or "")
            state = {"number": number, "url": full.get("html_url"), "open": full.get("state") == "open",
                     "closed_by": closed_by, "records": recs, "opened_at": full.get("created_at")}
    reasons = "\n".join(f"- {r}" for r in v["reasons"])

    if v["ok"]:
        if state is None:
            return {"action": "none", "verdict": "ok"}
        known = {c for r in state["records"] for c in r.get("checks") or []}
        standing = sorted(known & set(v.get("carried") or []))
        if standing:
            # Keep the failing set current here too: whatever else had failed is over, so if it fails
            # again it is new.
            if _last_checks(state["records"]) != set(standing):
                gh.comment(state["number"], "No alarm today; still standing.\n\n"
                           + _marker({"kind": "seen", "at": _iso(now), "checks": standing}))
            return {"action": "standing", "verdict": "ok", "issue": state["number"], "checks": standing}
        gh.comment(state["number"], f"Recovered at {_iso(now)}: the watchdog run {run_url} "
                                    f"completed with zero alarms.\n\n{_marker({'kind': 'recovered', 'at': _iso(now)})}")
        if state["open"]:
            gh.close(state["number"])
        page("OnScript recovered", f"Incident #{state['number']} cleared at {_iso(now)}.\n{run_url}",
             "low", state["url"])
        return {"action": "recovered", "verdict": "ok", "issue": state["number"]}

    # FAIL
    acknowledged_checks: set = set()
    acknowledged = state is not None and not state["open"] and state["closed_by"] not in BOT_LOGINS
    if acknowledged:
        # `seen` records keep the failing set current while nobody is being paged, so a check that
        # recovers and then fails again is new too.
        last = _last_checks(state["records"])
        current = set(v["checks"]) | (last & set(v.get("carried") or []))
        if current - last:
            acknowledged_checks, state = last, None   # something else broke: it gets its own incident below
        else:
            if current != last:
                gh.comment(state["number"], "Still acknowledged; the failing checks changed.\n\n"
                           + _marker({"kind": "seen", "at": _iso(now), "checks": sorted(current)}))
            print(f"incident #{state['number']} acknowledged (closed by a person); not paging. "
                  f"The external heartbeat still reports failure.")
            return {"action": "acknowledged", "verdict": "fail", "issue": state["number"]}

    # What this incident's records say is failing: today's alarms, plus any fault already known here that
    # still stands on a day it does not page. Without the second, that fault would be news again.
    known = _last_checks(state["records"]) if state is not None else acknowledged_checks
    checks = sorted(set(v["checks"]) | (known & set(v.get("carried") or [])))
    if state is None:
        title = f"{TITLE_PREFIX} {', '.join(v['checks'])[:120]}"
        body = (f"Opened by the watchdog at {_iso(now)}.\n\n{reasons}\n\nRun: {run_url}\n\n"
                f"**Acknowledge by closing this issue.** Until then the watchdog pages again every "
                f"day. It closes this issue itself, and pages once more, when a run is healthy again.")
        issue = gh.create(title, body)
        sent = delivered("OnScript incident: action needed",
                         f"{reasons}\n\nTap to open, close the issue to acknowledge.",
                         "high", issue.get("html_url"))
        # `opened` records what the issue shows, so closing it acknowledges that much even if ntfy was
        # down. Only `paged` counts as a page.
        gh.comment(issue["number"], f"{'Paged' if sent else 'Opened, page not delivered,'} at {_iso(now)}.\n\n"
                   + _marker({"kind": "paged" if sent else "opened", "at": _iso(now), "checks": checks}))
        return {"action": "opened", "verdict": "fail", "issue": issue["number"]}

    pages = [r for r in state["records"] if r.get("kind") == "paged"]
    last = max((_parse(r.get("at")) for r in pages), default=None, key=lambda d: d or datetime.min.replace(tzinfo=timezone.utc))
    last_checks = set(pages[-1].get("checks") or []) if pages else set()
    new_checks = sorted(set(v["checks"]) - last_checks)
    age_h = None if last is None else (now - last).total_seconds() / 3600.0
    if age_h is not None and age_h < DAILY_REPEAT_HOURS and not new_checks:
        return {"action": "held", "verdict": "fail", "issue": state["number"], "hours_since_page": round(age_h, 1)}
    opened = _parse(state.get("opened_at")) or now
    day_n = int((now - opened).total_seconds() // 86400) + 1
    why = f"new failing check(s): {', '.join(new_checks)}" if new_checks and pages else f"still failing, day {day_n}"
    if delivered(f"OnScript incident #{state['number']}: {why}",
                 f"{reasons}\n\nClose the issue to acknowledge.", "high", state["url"]):
        gh.comment(state["number"], f"Paged at {_iso(now)} ({why}).\n\n{reasons}\n\nRun: {run_url}\n\n"
                                    + _marker({"kind": "paged", "at": _iso(now), "checks": checks}))
    return {"action": "repaged", "verdict": "fail", "issue": state["number"], "why": why}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--job-status", required=True, help="${{ job.status }} at this step")
    ap.add_argument("--result-json", help="file the probe wrote with --result-json")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    ap.add_argument("--run-url", default="")
    ap.add_argument("--verdict-only", action="store_true", help="print the verdict and exit 0 (ok) / 1 (fail)")
    args = ap.parse_args(argv)
    v = verdict(args.job_status, args.result_json)
    print(json.dumps({"verdict": "ok" if v["ok"] else "fail", **v}, indent=2))
    if args.verdict_only:
        return 0 if v["ok"] else 1
    topic = os.environ.get("NTFY_TOPIC")
    sent: list[dict] = []

    def page(title, body, priority, click):
        r = ntfy_send(topic, title, body, priority=priority, click=click)
        sent.append(r)
        return r

    outcome = run_ledger(v, GitHub(args.repo), page, now=_now(), run_url=args.run_url)
    print(json.dumps(outcome))
    if any(not s.get("sent") for s in sent) and topic:
        print("::error::the incident page could not be delivered", file=sys.stderr)
        return 2  # the workflow's fallback dead-man pages instead
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
