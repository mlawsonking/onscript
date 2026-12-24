"""Watchdog: the OUTERMOST liveness probe (Art. XVI, §deploy-hardening 2026-07-25).

THE HOLE THIS CLOSES. Both pipeline workflows end with a `if: failure()` dead-man step. That step
lives INSIDE the job, so it can only fire if a job was created. On 2026-07-25 the 11:30 UTC RUN B
concluded `startup_failure` at 12:31 with ZERO jobs: GitHub never created the job, the dead-man step
therefore never existed, and the day's two Bluesky threads, site render, and symmetry audit were
skipped in COMPLETE SILENCE. Michael found it by asking, not by being paged. It was the first
startup_failure in the repo's run history, so this failure mode had never been exercised — the
recovery path we thought we had, we did not have.

Art. XVI already required this: "Failure notifications belong at the outermost layer so a scheduled
workflow reports failures that occur before main()" and "A liveness probe observes advancing data
rather than its own process." The in-job dead-man satisfied neither for a run that never started.
This module is that outermost layer, and it runs in a SEPARATE workflow so its own liveness does not
depend on the workflow it is watching.

TWO INDEPENDENT SIGNAL CLASSES, because either one alone is blind:

  RUN-LEVEL (did the machine run?) — reads the Actions API run history. Catches startup_failure,
  cancellation, a disabled workflow, and GitHub silently dropping the cron (it does this to repos
  after 60 days of inactivity). This is the check that would have caught 2026-07-25.

  DATA-LEVEL (did the output advance?) — reads the COMMITTED manifests. Catches a run that is green
  but produced nothing, which no exit code can report. Art. XVI's "observes advancing data".

On 2026-07-25 the data-level checks alone would NOT have paged: `assemble-latest.json` still read
day 2026-07-23 and product_day was 2026-07-24, a lag of 1, which is normal before the morning pass
lands. Only the run-level check saw it. Both classes are load-bearing; neither is decoration.

TWO EDGE PROBES (Session 63), because both classes above stop at the repository's edge. On
2026-07-29 the registrar suspended onscript.news over registrant-email verification and swapped its
nameservers to failed-whois-verification.namecheap.com. Every run stayed green and every manifest
advanced, because the DOMAIN sits downstream of everything those classes observe: the site built
perfectly, and the domain simply no longer pointed at it. Nothing paged (#220 was filed by hand).

  DOMAIN HEALTH (does the public edge serve OUR site?) fetches the site over the public domain and
  requires HTTP 200 plus the built site's marker. A registrar parking page also answers 200, so
  status alone cannot tell the site from its impostor.

  REGISTRAR STATE (is the registration itself sound?) reads the domain's RDAP record for hold and
  deletion statuses and for time-to-expiry, so the next suspension pages before the nameservers
  move, and an autorenew failure pages a month before it becomes an outage.

Both probes confirm before they page: a bad state must survive every retry, and transient network
trouble is skipped and logged, never alarmed (a probe that pages falsely erodes the pager). Network
use is read-only GETs; still no commits, no pushes, no API spend. Live fetching runs only under
--probe-domain / --probe-rdap, which the watchdog workflow passes; local runs stay offline.

PLATFORM NOTICES (2026-12-22). GitHub writes its deprecations and migrations onto our own runs, as
annotations nobody reads while the runs are green. "The ubuntu-latest label will migrate to Ubuntu
26" first appeared on 2026-09-17/18. The label moved on 2026-10-28, 41 days later, and every
workflow then failed at setup for two weeks. This probe reads those annotations and pages once for
each notice it has not paged before.

ACTIVATION. Scheduled workflows execute the default branch's copy of this module, so these probes,
and any future change here, go live when the commit lands on the default branch. The push is the
release act (docs/37 rule 14).

WHAT THIS MODULE DOES NOT DO. It cannot detect the platform failing to schedule the WATCHDOG. That
residual risk needs a probe outside GitHub (an external heartbeat that pages when OnScript stops
checking in). Documented in docs/07-OPERATIONS.md P11; it needs an external account, so it is
Michael's to set up.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config, denominators, ops, util

# --- Thresholds. Each one states its estimator, unit, window, and derivation (Art. XVI). ---

# Age of the newest COMPLETED run, in hours, before we call the scheduler dead.
# Derivation: both pipelines run two passes/day. The widest healthy gap is RUN A's 19:30 -> 09:30
# UTC = 14h. Observed GitHub schedule delay reached 61 min on 2026-07-25 (11:30 cron dispatched
# 12:31), and the jobs themselves run up to their 60-min timeout. 14 + 1 + 1 = 16h worst healthy
# case; 26h leaves a 10h margin and still fires well inside the day after BOTH passes of a workflow
# produce nothing. Tighter than 26 risks paging on a slow Saturday; looser loses a full day.
RUN_MAX_AGE_HOURS = 26.0

# Age of collect-latest.json, in hours, before the ingest side is called stale. Same derivation:
# RUN A rewrites this manifest on EVERY successful pass (unlike assemble-latest, below).
COLLECT_MANIFEST_MAX_AGE_HOURS = 26.0

# How far the last finalized day may legitimately trail product_day, in days.
# Derivation: readiness.MAX_WAIT_DAYS = 2, so the gate may HOLD a not-yet-ready day for two days
# before force-finalizing it. Add 1 for the pass that finalizes day D-1 during day D. A lag of 3 is
# therefore reachable without anything being wrong; 4 means the gate stopped advancing.
FINAL_DAY_MAX_LAG_DAYS = 3

# Attempts per edge probe and their spacing, in seconds. Derivation: a false page erodes the pager
# (docs/37 rule 14, one alert per failure mode), so a bad state must survive EVERY attempt before
# it alarms. Three attempts 20s apart span about a minute, which outlives a transient DNS or edge
# blip; the states these probes exist to catch (a registrar hold, a nameserver swap, an expired
# registration) persist for hours to days, so confirmation costs a minute and loses nothing.
# The 30s timeout is observed: rdap.org answered a first query at >20s on 2026-07-31.
PROBE_ATTEMPTS = 3
PROBE_RETRY_SLEEP_SECONDS = 20.0
PROBE_TIMEOUT_SECONDS = 30.0
_PROBE_MAX_BYTES = 2_000_000  # index.html is ~100KB; the cap only bounds a hostile impostor.

# The marker the built site emits in the <head> of EVERY page, from the single head template in
# pipeline/site.py. Chosen because it is static across days (titles change daily) and absent from
# any page this pipeline did not build. The suite pins it against the owning template AND the
# committed site (docs/37 rules 1 and 2), so it cannot drift from what production emits without a
# test failing, which would silently blind this probe.
SITE_MARKER = '<meta property="og:site_name" content="OnScript">'

DOMAIN_URL = f"{config.SITE_URL}/"
_DOMAIN_HOST = urllib.parse.urlsplit(config.SITE_URL).hostname or "onscript.news"
_PROBE_UA = f"onscript-watchdog/1 (+{config.SITE_URL})"

# rdap.org is the IANA bootstrap redirector: it 302s to the registry's own RDAP service (Identity
# Digital for .news, observed 2026-07-31). Queried instead of the registry URL directly so a
# registry-side RDAP migration cannot silently blind the probe.
RDAP_URL = f"https://rdap.org/domain/{_DOMAIN_HOST}"

# Days of registration remaining below which the probe alarms. Derivation: renewal is one
# registrar action with no external dependency; 30 days spans two of Michael's monthly ops checks,
# so an autorenew failure surfaces twice before it can become an outage.
RDAP_EXPIRY_MIN_DAYS = 30

# EPP status tokens meaning the registry or registrar has taken the domain out of service or is
# about to: client/server hold (the 2026-07-29 suspension class), redemption period and pending
# delete (the post-expiry death spiral). Matched against lowercased, space-stripped status strings
# so both RDAP spellings ("client hold" and "clientHold") hit. The only RFC 8056 statuses
# containing these substrings are exactly the out-of-service ones; "client transfer prohibited",
# the normal locked state, does not match.
RDAP_BAD_STATUS_TOKENS = ("hold", "redemption", "pendingdelete")

# Days from the product day to the committed roster's horizon (denominators.roster_horizon) at or
# below which the probe alarms. Past the horizon every page prints bare counts with no party total
# (S74-11, F1); that is safe but it is a loss of information the operator should see coming.
# Derivation: a refresh is one builder run at a pinned revision, the old/new diff, a corrections
# check and a release push (docs/07 P13), about an hour of work; 14 days spans two Monday rituals
# (§3), so the warning is seen at least twice before the totals drop. The alarm can be
# unactionable for a while: at a Congress boundary upstream lists the new terms only after they
# begin (S74-13: the horizon stays 2027-01-02 until congress-legislators lists the 120th). It
# stops as soon as a refreshed snapshot moves the horizon more than 14 days past the product day.
ROSTER_HORIZON_WARN_DAYS = 14
# The days-left values on which the warning pages. Between them the finding is carried without a
# page. Past the horizon every tick pages, because pages are then printing bare counts.
ROSTER_HORIZON_PAGE_DAYS = frozenset({14, 7, 3, 1, 0})

# How far back the notice probe reads runs, in hours. Derivation: ticks are 10 h and 14 h apart and
# GitHub starts them up to 90 minutes late, so 50 h still covers a run after two missed ticks. The
# cap bounds the API calls: about ten runs a day at two calls each is about 40 of the token's 1,000
# an hour.
NOTICE_LOOKBACK_HOURS = 50
NOTICE_MAX_RUNS = 60

# The words GitHub uses when something we depend on is about to change under us. Matched against the
# annotations of our own runs; both notices this project has received match, and the suite holds the
# real ones as fixtures. Our own annotations must not match: a test checks every one we can write.
_NOTICE_RE = re.compile(
    r"deprecat|\bmigrat|\bbrown-?outs?\b|\bsunset|\bend[- ]of[- ](?:life|support)\b|\bretire"
    r"|\bno longer (?:be )?(?:supported|available|work)"
    r"|\b(?:will|is|are)(?: soon)?(?: be)? (?:removed|disabled|discontinued|unsupported)\b",
    re.IGNORECASE)

_OK, _ALARM = "ok", "alarm"


def _get(run: dict, *names):
    """Read a field across the two shapes the Actions API is consumed in: `gh api` returns
    snake_case (created_at), `gh run list --json` returns camelCase (createdAt). Accepting both
    means a future change of call site cannot silently blind the probe."""
    for n in names:
        if run.get(n) is not None:
            return run[n]
    return None


def _parse_iso(s: str | None) -> datetime | None:
    """Parse to an AWARE UTC instant. A naive input is read as UTC rather than left naive, because
    a naive/aware subtraction raises TypeError and would take the probe down instead of paging."""
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _finding(check: str, level: str, detail: str, **evidence) -> dict:
    """`carried=True` marks a fault that still stands on a day it does not page, so the incident
    ledger does not report it as recovered."""
    return {"check": check, "level": level, "detail": detail, "evidence": evidence}


def _hours_since(then: datetime | None, now: datetime) -> float | None:
    if then is None:
        return None
    return round((now - then).total_seconds() / 3600.0, 2)


# ---------------------------------------------------------------------------
# RUN-LEVEL: did the machine actually run, and did it end green?
# ---------------------------------------------------------------------------
def check_runs(label: str, runs: list[dict] | None, now: datetime,
               *, max_age_hours: float = RUN_MAX_AGE_HOURS) -> list[dict]:
    """Judge one workflow's recent run history. `runs` is newest-first or any order; we sort.

    `None` means the caller did not supply history (local invocation without a token). That is
    reported as a NOTE, never as OK: a probe that cannot see must not claim health.
    """
    if runs is None:
        return [_finding(f"{label}_runs", "note", "no run history supplied — run-level checks skipped")]
    if not runs:
        return [_finding(f"{label}_runs", _ALARM,
                         f"{label}: the Actions API returned NO runs at all — workflow deleted, "
                         f"renamed, or Actions disabled for this repo")]

    completed = [r for r in runs if _get(r, "status") == "completed"]
    if not completed:
        # Everything in the window is still queued/in_progress. Not health, but not yet failure:
        # a long RUN A (63 min observed) legitimately looks like this. Report, do not page.
        return [_finding(f"{label}_runs", "note",
                         f"{label}: {len(runs)} run(s) in flight, none completed in the window")]

    latest = max(completed, key=lambda r: str(_get(r, "created_at", "createdAt") or ""))
    conclusion = _get(latest, "conclusion")
    created = _parse_iso(_get(latest, "created_at", "createdAt"))
    age = _hours_since(created, now)
    url = _get(latest, "html_url", "url") or ""
    out: list[dict] = []

    if conclusion != "success":
        # THE 2026-07-25 CHECK. `startup_failure` lands here, and so does cancelled/timed_out/
        # failure. Anything that is not success is a day at risk, and it self-clears the moment a
        # later run succeeds, so no state file is needed to stop repeat pages.
        out.append(_finding(f"{label}_conclusion", _ALARM,
                            f"{label}: last completed run concluded '{conclusion}', not success",
                            conclusion=conclusion, run_url=url, age_hours=age))
    if age is None:
        # The API always carries created_at. If it does not, staleness is UNKNOWABLE, and a probe
        # that cannot judge must not report health (same rule as absent history, above).
        out.append(_finding(f"{label}_scheduler", _ALARM,
                            f"{label}: newest completed run has no readable created_at, so its age "
                            f"cannot be judged", raw=_get(latest, "created_at", "createdAt")))
    elif age > max_age_hours:
        # No successful dispatch in a full cadence window. GitHub disables cron on repos after 60
        # days without activity; a schedule that silently stops looks exactly like this.
        out.append(_finding(f"{label}_scheduler", _ALARM,
                            f"{label}: newest completed run is {age}h old (>{max_age_hours}h) — "
                            f"the schedule appears to have stopped firing",
                            age_hours=age, threshold_hours=max_age_hours, run_url=url))
    elif any(_get(r, "event") for r in completed):
        # A manual dispatch makes the newest run fresh while the cron is dead, so the schedule is
        # judged on its own runs. History without `event` (a local caller) keeps the check above.
        fired = max((str(_get(r, "created_at", "createdAt") or "") for r in completed
                     if _get(r, "event") == "schedule"), default="")
        cron_age = _hours_since(_parse_iso(fired), now)
        if cron_age is None or cron_age > max_age_hours:
            last = f"is {cron_age}h old" if cron_age is not None else "is not in the recent history"
            out.append(_finding(f"{label}_scheduler", _ALARM,
                                f"{label}: the newest scheduled run {last} (>{max_age_hours}h); only "
                                f"manual runs are keeping it fresh",
                                age_hours=cron_age, threshold_hours=max_age_hours, run_url=url))
    if not out:
        out.append(_finding(f"{label}_runs", _OK,
                            f"{label}: last completed run succeeded {age}h ago", age_hours=age))
    return out


# ---------------------------------------------------------------------------
# DATA-LEVEL: did the committed output advance? (Art. XVI liveness)
# ---------------------------------------------------------------------------
def check_manifests(derived: Path, now: datetime, product_day: str) -> list[dict]:
    """Read the committed record, not the process. A green run that wrote nothing fails here."""
    out: list[dict] = []
    mdir = Path(derived) / "manifest"

    collect = util.read_json(mdir / "collect-latest.json", None)
    if not collect:
        out.append(_finding("collect_manifest", _ALARM,
                            "collect-latest.json is missing — RUN A has never committed here"))
    else:
        age = _hours_since(_parse_iso(collect.get("generated_at")), now)
        if age is None:
            out.append(_finding("collect_manifest", _ALARM,
                                "collect-latest.json has no readable generated_at",
                                generated_at=collect.get("generated_at")))
        elif age > COLLECT_MANIFEST_MAX_AGE_HOURS:
            out.append(_finding("collect_freshness", _ALARM,
                                f"ingest is stale: collect-latest.json is {age}h old "
                                f"(>{COLLECT_MANIFEST_MAX_AGE_HOURS}h)",
                                age_hours=age, run_id=collect.get("run_id")))
        else:
            out.append(_finding("collect_freshness", _OK, f"ingest fresh ({age}h)", age_hours=age))
        # RUN A pages a degraded pull once, in the run itself. Judged here too, it stays an open
        # incident until a pull is whole again.
        if collect.get("degraded"):
            why = "; ".join(str(a) for a in collect.get("alerts") or []) or "no reason recorded"
            out.append(_finding("collect_degraded", _ALARM,
                                f"the last collect was degraded: {why}", run_id=collect.get("run_id")))

    assemble = util.read_json(mdir / "assemble-latest.json", None)
    if not assemble or not assemble.get("day"):
        out.append(_finding("assemble_manifest", _ALARM,
                            "assemble-latest.json is missing or has no day — nothing was ever "
                            "finalized"))
        return out

    final_day = assemble["day"]
    try:
        lag = (datetime.fromisoformat(product_day).date()
               - datetime.fromisoformat(final_day).date()).days
    except ValueError:
        out.append(_finding("publication_advance", _ALARM,
                            f"assemble-latest.json day is unparseable: {final_day!r}"))
        return out

    if lag > FINAL_DAY_MAX_LAG_DAYS:
        out.append(_finding("publication_advance", _ALARM,
                            f"the series has stopped advancing: last finalized day {final_day} "
                            f"trails product day {product_day} by {lag}d "
                            f"(>{FINAL_DAY_MAX_LAG_DAYS}d, the readiness gate's own hold ceiling)",
                            final_day=final_day, product_day=product_day, lag_days=lag))
    else:
        out.append(_finding("publication_advance", _OK,
                            f"last finalized day {final_day}, {lag}d behind product day",
                            final_day=final_day, lag_days=lag))

    # A finalized day always leaves a post manifest, in dry-run as well as live (the manifests
    # from 2026-07-13 predate POSTING_ENABLED going true on 2026-07-21). A finalized day with no
    # post manifest means assemble finished the data leg and lost the publication leg silently.
    post = mdir / f"post-{final_day}.json"
    if not post.exists():
        out.append(_finding("post_manifest", _ALARM,
                            f"day {final_day} was finalized but {post.name} does not exist — the "
                            f"posting leg did not complete", final_day=final_day))
    else:
        out.append(_finding("post_manifest", _OK, f"{post.name} present", final_day=final_day))
    return out


# ---------------------------------------------------------------------------
# EDGE-LEVEL: does the public domain serve OUR site, and is the registration sound?
# The network happens in fetch_domain/fetch_rdap (below); the judgment functions are pure so the
# suite can replay the 2026-07-29 suspension offline, at $0, forever.
# ---------------------------------------------------------------------------
def _resolve_host(host: str) -> list[str]:
    """Best-effort address lookup, for alarm evidence only ("naming the resolved state"). Returns
    [] on failure, never raises: evidence gathering may not take down the probe."""
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
        return sorted({str(i[4][0]) for i in infos})
    except OSError:
        return []


def _http_get(url: str, timeout: float) -> tuple[int, str, bytes]:
    """One GET, redirects followed (the site 301s apex to www). Returns (status, final_url, body).
    Raises; classification belongs to the callers' retry loops."""
    req = urllib.request.Request(url, headers={"User-Agent": _PROBE_UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        status = getattr(resp, "status", None) or resp.getcode()
        return status, resp.geturl(), resp.read(_PROBE_MAX_BYTES)


def fetch_domain(url: str = DOMAIN_URL, *, marker: str = SITE_MARKER,
                 attempts: int = PROBE_ATTEMPTS, timeout: float = PROBE_TIMEOUT_SECONDS,
                 sleep=time.sleep) -> dict:
    """Live-fetch the public site and summarize for check_domain. Never raises: every failure is
    classified, because taking the probe down is the one outcome a dead-man may never have.

    Classes: `ok` (200 + marker), `no_marker` (200 without it: a parking page looks exactly like
    this), `http_error` (any non-200 answer), `dns_failure` (the name did not resolve), and
    `unreachable` (resolved but no HTTP conversation). A success ends the retry loop; otherwise
    every attempt's class is recorded so the judge can tell a confirmed state from a flaky path.
    """
    host = urllib.parse.urlsplit(url).hostname or url
    tried: list[str] = []
    outcome: dict = {"class": "unreachable", "error": "not attempted"}
    for i in range(max(1, attempts)):
        if i:
            sleep(PROBE_RETRY_SLEEP_SECONDS)
        try:
            status, final_url, body = _http_get(url, timeout)
            if status == 200 and marker in body.decode("utf-8", "replace"):
                outcome = {"class": "ok", "status": status, "final_url": final_url}
            elif status == 200:
                outcome = {"class": "no_marker", "status": status, "final_url": final_url,
                           "resolved": _resolve_host(host)}
            else:
                outcome = {"class": "http_error", "status": status, "final_url": final_url,
                           "resolved": _resolve_host(host)}
        except urllib.error.HTTPError as e:
            outcome = {"class": "http_error", "status": e.code, "final_url": e.geturl(),
                       "resolved": _resolve_host(host)}
        except urllib.error.URLError as e:
            if isinstance(getattr(e, "reason", None), socket.gaierror):
                outcome = {"class": "dns_failure", "error": str(e.reason)}
            else:
                outcome = {"class": "unreachable", "error": str(getattr(e, "reason", e)),
                           "resolved": _resolve_host(host)}
        except Exception as e:  # noqa: BLE001 - classify, never die
            outcome = {"class": "unreachable", "error": f"{type(e).__name__}: {e}",
                       "resolved": _resolve_host(host)}
        tried.append(outcome["class"])
        if outcome["class"] == "ok":
            break
    outcome["attempt_classes"] = tried
    return outcome


def fetch_rdap(url: str = RDAP_URL, *, attempts: int = PROBE_ATTEMPTS,
               timeout: float = PROBE_TIMEOUT_SECONDS, sleep=time.sleep) -> dict:
    """Live RDAP query via the bootstrap redirector, summarized for check_rdap. Never raises.

    A 404 is a definitive registry answer (the domain is not registered) and returns immediately.
    Everything else retries, and a final failure reports class `network_error`, which the judge
    logs and skips: rdap.org throttles by IP, and a throttled probe is not a broken domain.
    """
    outcome: dict = {"class": "network_error", "error": "not attempted"}
    for i in range(max(1, attempts)):
        if i:
            sleep(PROBE_RETRY_SLEEP_SECONDS)
        try:
            status, final_url, body = _http_get(url, timeout)
            record = json.loads(body.decode("utf-8", "replace"))
            return {"class": "record", "record": record, "final_url": final_url,
                    "status": status}
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"class": "not_found", "status": 404}
            outcome = {"class": "network_error", "error": f"HTTP {e.code}"}
        except json.JSONDecodeError as e:
            outcome = {"class": "network_error", "error": f"unparseable RDAP payload: {e}"}
        except Exception as e:  # noqa: BLE001 - classify, never die
            outcome = {"class": "network_error", "error": f"{type(e).__name__}: {e}"}
    return outcome


def check_domain(outcome: dict | None, *, url: str = DOMAIN_URL) -> list[dict]:
    """Judge one summarized domain fetch. Pure: the network happened in fetch_domain.

    `None` means the probe was not run (local invocation without --probe-domain). That is a NOTE,
    never an OK: a probe that did not look must not claim health (same rule as absent run history).
    """
    if outcome is None:
        return [_finding("domain_health", "note",
                         "domain probe not run (enable with --probe-domain)")]
    cls = outcome.get("class")
    tried = outcome.get("attempt_classes") or ([cls] if cls else [])
    ev = {k: outcome[k] for k in ("status", "final_url", "resolved", "error") if outcome.get(k)}
    ev["attempt_classes"] = tried
    if cls == "ok":
        return [_finding("domain_health", _OK,
                         f"{url} answers HTTP 200 and serves the built site", **ev)]
    if cls == "no_marker":
        # THE 2026-07-29 CHECK. The registrar's parking nameservers serve a 200 of their own, so
        # the day the suspension happened this is what the domain looked like: green to a status
        # check, gone to every reader.
        return [_finding("domain_health", _ALARM,
                         f"{url} answers HTTP 200 WITHOUT the built-site marker: the domain is "
                         f"serving a page this pipeline did not build (registrar parking looks "
                         f"exactly like this; on 2026-07-29 the nameservers were swapped to "
                         f"failed-whois-verification.namecheap.com and nothing paged)", **ev)]
    if cls == "http_error":
        # A served status is a resolved state, not noise: something answered, and it is not the
        # site. It survived every retry (a success would have ended the loop).
        return [_finding("domain_health", _ALARM,
                         f"{url} answers HTTP {outcome.get('status')}, not the built site", **ev)]
    if cls in ("dns_failure", "unreachable") and tried and all(t == cls for t in tried):
        # No HTTP conversation at all, and every attempt failed the SAME way: confirmed, not
        # flaky. A registry hold pulls the zone, so from outside serverHold looks like a name
        # that stopped resolving.
        state = ("the name does not resolve (a registry hold removes the delegation; this is "
                 "what serverHold looks like from outside)" if cls == "dns_failure" else
                 f"the host is unreachable ({outcome.get('error')})")
        return [_finding("domain_health", _ALARM,
                         f"{url} failed all {len(tried)} attempts: {state}", **ev)]
    # Attempts disagreed about what is wrong. That is a flaky path, not a state; skip and log.
    return [_finding("domain_health", "note",
                     f"transient network trouble reaching {url}; skipping this tick rather than "
                     f"paging falsely (attempt classes: {', '.join(tried)}). A real outage fails "
                     f"every attempt identically and alarms.", **ev)]


def check_rdap(outcome: dict | None, now: datetime) -> list[dict]:
    """Judge one summarized RDAP query. Pure: the network happened in fetch_rdap."""
    if outcome is None:
        return [_finding("registrar", "note",
                         "registrar probe not run (enable with --probe-rdap)")]
    cls = outcome.get("class")
    if cls == "not_found":
        return [_finding("registrar", _ALARM,
                         f"RDAP answers 404 for {_DOMAIN_HOST}: the registry has NO record of the "
                         f"domain (deleted, or lost past redemption)")]
    if cls != "record":
        # Skip-and-log, per the same rule as source outages: rdap.org throttles by IP and had a
        # >20s first answer on 2026-07-31. A flaky third-party probe must not page.
        return [_finding("registrar", "note",
                         f"RDAP unreachable this tick ({outcome.get('error')}); skipping rather "
                         f"than paging falsely. A registry state persists and will be seen by the "
                         f"next tick.")]
    record = outcome.get("record") or {}
    out: list[dict] = []
    statuses = [str(s) for s in (record.get("status") or [])]
    bad = sorted({s for s in statuses
                  if any(t in s.lower().replace(" ", "") for t in RDAP_BAD_STATUS_TOKENS)})
    if bad:
        out.append(_finding("registrar_status", _ALARM,
                            f"the registry reports an out-of-service state on {_DOMAIN_HOST}: "
                            f"{', '.join(bad)} (the 2026-07-29 suspension class: the domain is, "
                            f"or is about to be, off the air regardless of what this repo does)",
                            status=statuses))
    expiry = None
    for e in record.get("events") or []:
        if e.get("eventAction") == "expiration":
            expiry = _parse_iso(e.get("eventDate"))
            break
    if expiry is None:
        out.append(_finding("registrar_expiry", _ALARM,
                            f"the RDAP record for {_DOMAIN_HOST} has no readable expiration "
                            f"event, so time-to-expiry cannot be judged; a probe that cannot "
                            f"judge must not report health", events=record.get("events")))
    else:
        days = round((expiry - now).total_seconds() / 86400.0, 1)
        if days < RDAP_EXPIRY_MIN_DAYS:
            out.append(_finding("registrar_expiry", _ALARM,
                                f"{_DOMAIN_HOST} expires in {days}d "
                                f"(<{RDAP_EXPIRY_MIN_DAYS}d): renew at the registrar NOW",
                                days_left=days, expires=expiry.strftime("%Y-%m-%dT%H:%M:%SZ")))
        elif not bad:
            out.append(_finding("registrar", _OK,
                                f"registration sound: {days}d to expiry, status {statuses}",
                                days_left=days))
    return out


def check_roster_horizon(product_day: str, roster_table: dict | None = None) -> list[dict]:
    """Judge the committed date-effective roster against the product day. Reads the committed
    snapshot (data/reference), never the network."""
    table = roster_table if roster_table is not None else denominators.load_roster()
    horizon = denominators.roster_horizon(table)
    revision = str(((table.get("provenance") or {}).get("revision")) or "")[:7] or None
    if not horizon:
        return [_finding("roster_horizon", _ALARM,
                         "the committed date-effective roster speaks for no day: every page prints "
                         "bare counts with no party total", revision=revision)]
    try:
        days_left = (datetime.fromisoformat(horizon).date()
                     - datetime.fromisoformat(product_day).date()).days
    except ValueError:
        return [_finding("roster_horizon", _ALARM,
                         f"cannot compare roster horizon {horizon!r} with product day {product_day!r}")]
    evidence = {"roster_horizon": horizon, "days_left": days_left, "revision": revision}
    if days_left < 0:
        return [_finding("roster_horizon", _ALARM,
                         f"the date-effective roster ends {horizon}, {-days_left}d before product day "
                         f"{product_day}: pages print bare counts until the roster is refreshed "
                         f"(docs/07 P13)", stage="expired", **evidence)]
    if days_left <= ROSTER_HORIZON_WARN_DAYS and days_left not in ROSTER_HORIZON_PAGE_DAYS:
        # R-74.17 (S74-14): inside the warning window the finding is carried on every tick, but it
        # pages only on the set days. A page that fires twice a day for seventeen days and cannot
        # be acted on is how the October outage's alerts stopped being read.
        return [_finding("roster_horizon", _OK,
                         f"date-effective roster ends {horizon}, {days_left}d ahead (inside the "
                         f"{ROSTER_HORIZON_WARN_DAYS}d warning window; pages on days "
                         f"{sorted(ROSTER_HORIZON_PAGE_DAYS, reverse=True)}; docs/07 P13)",
                         carried=True, **evidence)]
    if days_left <= ROSTER_HORIZON_WARN_DAYS:
        return [_finding("roster_horizon", _ALARM,
                         f"the date-effective roster ends {horizon}, {days_left}d after product day "
                         f"{product_day} (<={ROSTER_HORIZON_WARN_DAYS}d): refresh it (docs/07 P13) or "
                         f"pages print bare counts from the day after", **evidence)]
    return [_finding("roster_horizon", _OK,
                     f"date-effective roster ({revision}) speaks through {horizon}, {days_left}d ahead",
                     **evidence)]


def nomenclature_index_pages(age_days: int) -> bool:
    """S74-15 P1c, the R-74.17 pattern: a stale name index pages on the day its age first exceeds
    config.NOMENCLATURE_INDEX_MAX_AGE_DAYS and every 7 days after; between those days the finding is
    carried without a page."""
    over = age_days - config.NOMENCLATURE_INDEX_MAX_AGE_DAYS
    return over >= 1 and (over - 1) % 7 == 0


def check_nomenclature_index(product_day: str, index_age: dict | None = None) -> list[dict]:
    """Judge the committed bill-and-committee name index's age against the product day. Reads the
    committed verdicts table (data/reference), never the network. The import is lazy and guarded so
    a broken table yields an alarm finding, never a watchdog that fails to start (docs/37 rule 4)."""
    if index_age is None:
        try:
            from . import nomenclature
            index_age = nomenclature.index_age(product_day)
        except Exception as e:   # noqa: BLE001 - the probe reports, it never dies on its input
            return [_finding("nomenclature_index", _ALARM,
                             f"cannot read the committed name index: {type(e).__name__}: {e}",
                             stage="unreadable")]
    version, age = index_age.get("index_version"), index_age.get("age_days")
    limit = config.NOMENCLATURE_INDEX_MAX_AGE_DAYS
    if not version or age is None:
        return [_finding("nomenclature_index", _ALARM,
                         "no committed name index: every bill title passes the name gate as a "
                         "message (docs/07 P14)", stage="missing")]
    evidence = {"index_version": version, "age_days": age, "max_age_days": limit}
    if age <= limit:
        return [_finding("nomenclature_index", _OK,
                         f"name index fetched {version}, {age}d old (limit {limit}d)", **evidence)]
    detail = (f"the bill-and-committee name index was fetched {version}, {age}d before product day "
              f"{product_day} (>{limit}d): bills introduced since then pass the name gate as "
              f"messages; refresh it (docs/07 P14)")
    if nomenclature_index_pages(age):
        return [_finding("nomenclature_index", _ALARM, detail, **evidence)]
    return [_finding("nomenclature_index", _OK,
                     detail + f"; pages when the age is {limit + 1}d and every 7d after",
                     carried=True, **evidence)]


# ---------------------------------------------------------------------------
# PLATFORM NOTICES: what is GitHub warning us about, on our own runs?
# The network is in fetch_notices; the judgment is pure and replays the real annotations.
# ---------------------------------------------------------------------------
def _github_json(path: str):
    """One read of the Actions API. Raises; fetch_notices classifies."""
    headers = {"User-Agent": _PROBE_UA, "Accept": "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GH_TOKEN']}"
    request = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(request, timeout=PROBE_TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def _notice_text(annotation: dict) -> str:
    """One line, without the quotes GitHub wraps around some of them. One line also matters because
    the alarm is printed as a workflow command."""
    return " ".join(str(annotation.get("message") or "").split()).strip('"')


def is_platform_notice(annotation: dict) -> bool:
    """A deprecation or migration GitHub announced, and not one of this module's own alarms, which
    appear as annotations on the watchdog's run and would otherwise be read back as news."""
    text = _notice_text(annotation)
    return not text.startswith("watchdog ") and bool(_NOTICE_RE.search(text))


def notice_key(text: str) -> str:
    """The identity a notice is paged once under. GitHub lists the affected actions inside the text,
    so one deprecation reads differently on each workflow; the list is not part of the identity."""
    plain = re.sub(r"[\w./-]+@[\w.-]+,?", " ", text.lower())
    return hashlib.sha256(" ".join(plain.split()).encode("utf-8")).hexdigest()[:16]


def fetch_notices(repo: str, now: datetime, *, get=_github_json) -> dict:
    """Read the annotations on main's recent runs. Never raises.

    Classes: `ok` with the notices found, `refused` when GitHub answers 401, 403 or 404 (a missing
    `checks: read` permission looks like this and would otherwise leave the probe blind for good),
    and `network_error` for anything that may pass by itself."""
    since = (now - timedelta(hours=NOTICE_LOOKBACK_HOURS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    notices: dict[str, dict] = {}
    try:
        listing = get(f"/repos/{repo}/actions/runs?branch=main&status=completed&per_page=100"
                      f"&created=%3E%3D{since}")
        # A pull request can write any annotation it likes, so only main's own runs are read.
        runs = [run for run in listing.get("workflow_runs") or []
                if run.get("event") not in ("pull_request", "pull_request_target")][:NOTICE_MAX_RUNS]
        for run in runs:
            jobs = get(f"/repos/{repo}/actions/runs/{run['id']}/jobs?per_page=100").get("jobs") or []
            for job in jobs:
                if job.get("conclusion") == "skipped":
                    continue
                for annotation in get(f"/repos/{repo}/check-runs/{job['id']}/annotations") or []:
                    if not is_platform_notice(annotation):
                        continue
                    text = _notice_text(annotation)
                    row = notices.setdefault(notice_key(text), {
                        "message": text, "run_url": run.get("html_url"), "workflows": []})
                    name = str(run.get("path") or "?").rsplit("/", 1)[-1]
                    if name not in row["workflows"]:
                        row["workflows"].append(name)
    except urllib.error.HTTPError as error:
        cls = "refused" if error.code in (401, 403, 404) else "network_error"
        return {"class": cls, "error": f"HTTP {error.code}", "notices": notices}
    except Exception as error:  # noqa: BLE001 - classify, never die
        return {"class": "network_error", "error": f"{type(error).__name__}: {error}",
                "notices": notices}
    return {"class": "ok", "runs": len(runs), "notices": notices}


def check_notices(outcome: dict | None, paged: dict | None = None) -> list[dict]:
    """Judge what fetch_notices found against the notices already paged. A new one alarms once; after
    that it stays in the report as a note for as long as GitHub keeps writing it."""
    if outcome is None:
        return [_finding("runner_notices", "note",
                         "notice probe not run (enable with --probe-notices)")]
    paged = paged or {}
    notices = dict(outcome.get("notices") or {})
    if outcome.get("class") == "refused":
        text = (f"GitHub refused to let the watchdog read run annotations ({outcome.get('error')}); "
                f"until it can, a deprecation notice goes unseen (watchdog.yml needs checks: read)")
        notices[notice_key(text)] = {"message": text, "workflows": ["watchdog.yml"], "run_url": None}
    out = []
    for key, row in sorted(notices.items()):
        where = ", ".join(sorted(row["workflows"]))
        evidence = {"notice": key, "message": row["message"], "run_url": row.get("run_url")}
        if key in paged:
            out.append(_finding("runner_notice", "note",
                                f"still showing on {where}, paged {paged[key].get('paged_at')}: "
                                f"{row['message'][:200]}", **evidence))
        else:
            out.append(_finding("runner_notice", _ALARM,
                                f"new platform notice on {where}: {row['message'][:600]}", **evidence))
    if outcome.get("class") == "network_error":
        out.append(_finding("runner_notices", "note",
                            f"run annotations could not all be read this tick ({outcome.get('error')}); "
                            f"the next tick reads the same runs"))
    elif not out:
        out.append(_finding("runner_notices", _OK,
                            f"no platform notice on the last {outcome.get('runs', 0)} runs"))
    return out


def load_paged_notices(path: Path | None) -> dict:
    """The notices already paged, or nothing at all. A lost or unreadable record costs one repeated
    page; reading it as "everything was paged" would cost a missed one."""
    try:
        record = json.loads(Path(path).read_text(encoding="utf-8")) if path else {}
        paged = record.get("paged")
        return {key: row for key, row in paged.items() if isinstance(row, dict)}
    except (OSError, ValueError, AttributeError):
        return {}


def save_paged_notices(path: Path, paged: dict, alarms: list[dict], now: datetime) -> dict:
    """Add the notices that were just paged and write the record."""
    paged = dict(paged)
    for finding in alarms:
        key = finding["evidence"].get("notice")
        if key:
            paged[key] = {"paged_at": now.strftime("%Y-%m-%d"), "message": finding["evidence"]["message"]}
    util.write_json(Path(path), {"schema_version": 1, "paged": paged})
    return paged


def evaluate(*, derived: Path, now: datetime, product_day: str,
             collect_runs: list[dict] | None = None,
             assemble_runs: list[dict] | None = None,
             domain_outcome: dict | None = None,
             rdap_outcome: dict | None = None,
             roster_table: dict | None = None,
             notice_outcome: dict | None = None, paged_notices: dict | None = None) -> dict:
    """Full probe. Returns {findings, alarms, ok}. Pure: no network, no writes, no clock reads.
    The edge outcomes are pre-fetched summaries (fetch_domain/fetch_rdap) or None for not-run.
    `roster_table` defaults to the committed date-effective roster."""
    findings = (check_runs("collect", collect_runs, now)
                + check_runs("assemble", assemble_runs, now)
                + check_manifests(derived, now, product_day)
                + check_roster_horizon(product_day, roster_table)
                + check_nomenclature_index(product_day)
                + check_domain(domain_outcome)
                + check_rdap(rdap_outcome, now)
                + check_notices(notice_outcome, paged_notices))
    alarms = [f for f in findings if f["level"] == _ALARM]
    return {"findings": findings, "alarms": alarms, "ok": not alarms,
            "checked_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "product_day": product_day}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _load_runs(path: str | None) -> list[dict] | None:
    if not path:
        return None
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data.get("workflow_runs", data) if isinstance(data, dict) else data


def _report(result: dict) -> str:
    lines = [f"OnScript watchdog {result['checked_at']} (product day {result['product_day']})"]
    for f in result["findings"]:
        lines.append(f"  [{f['level'].upper():5}] {f['check']}: {f['detail']}")
    lines.append(f"  {len(result['alarms'])} alarm(s)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="OnScript outermost liveness probe")
    ap.add_argument("--collect-runs", help="JSON file of collect.yml run history (gh api)")
    ap.add_argument("--assemble-runs", help="JSON file of assemble.yml run history (gh api)")
    ap.add_argument("--derived", default=str(config.DERIVED))
    ap.add_argument("--now", help="ISO instant to judge against (testing)")
    ap.add_argument("--product-day", help="override product day (testing)")
    ap.add_argument("--no-notify", action="store_true", help="print only, never page")
    ap.add_argument("--result-json",
                    help="also write the full result (findings and alarms) to this file, for the "
                         "external heartbeat and the incident ledger (scripts/ops/incident_ledger.py)")
    ap.add_argument("--probe-domain", action="store_true",
                    help="live-fetch the public site (network; the workflow passes this)")
    ap.add_argument("--probe-rdap", action="store_true",
                    help="live-query RDAP for the domain (network; the workflow passes this)")
    ap.add_argument("--probe-notices", action="store_true",
                    help="read GitHub's annotations on main's recent runs (network; needs "
                         "GITHUB_REPOSITORY and, in Actions, checks: read)")
    ap.add_argument("--paged-notices", type=Path, metavar="FILE",
                    help="the record of notices already paged, read before and written after")
    ap.add_argument("--page-notices-directly", action="store_true",
                    help="treat a new platform notice as an advisory: this probe pages it itself, "
                         "once, even under --no-notify, and the result file lists it under "
                         "'advisories' instead of 'alarms', so the incident ledger and the "
                         "heartbeat judge failures only")
    args = ap.parse_args(argv)

    now = _parse_iso(args.now) or datetime.now(timezone.utc)
    paged = load_paged_notices(args.paged_notices)
    result = evaluate(derived=Path(args.derived), now=now,
                      product_day=args.product_day or util.product_day(),
                      collect_runs=_load_runs(args.collect_runs),
                      assemble_runs=_load_runs(args.assemble_runs),
                      domain_outcome=fetch_domain() if args.probe_domain else None,
                      rdap_outcome=fetch_rdap() if args.probe_rdap else None,
                      notice_outcome=(fetch_notices(os.environ.get("GITHUB_REPOSITORY", ""), now)
                                      if args.probe_notices else None),
                      paged_notices=paged)
    report = _report(result)
    print(report)
    # A platform notice is an advisory, not an incident (merge of the notices probe with the Audit C
    # incident ledger, 2026-12-23). With --page-notices-directly the probe keeps main's rule for
    # them, one page each and a record of it, and hands the ledger a result whose alarms are
    # failures only. Without the flag nothing changes: a notice is an alarm like any other.
    advisories = ([f for f in result["alarms"] if f["check"] == "runner_notice"]
                  if args.page_notices_directly else [])
    failures = [f for f in result["alarms"] if f not in advisories]
    if args.result_json:
        # Written before any paging, so a page that fails cannot cost the verdict its evidence.
        handed = (dict(result, alarms=failures, advisories=advisories, ok=not failures)
                  if args.page_notices_directly else result)
        Path(args.result_json).write_text(json.dumps(handed, indent=2, default=str) + "\n",
                                          encoding="utf-8")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:  # pragma: no cover - Actions only
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"### Watchdog\n\n```\n{report}\n```\n")

    for f in result["alarms"]:  # annotate so the run page carries the reason, not just ntfy
        print(f"::error::watchdog {f['check']}: {f['detail']}")

    repo = os.environ.get("GITHUB_REPOSITORY", "")
    link = f"\n\nhttps://github.com/{repo}/actions" if repo else ""
    sent = False
    if failures and not args.no_notify:
        body = "\n".join(f"- {f['detail']}" for f in failures)
        sent = ops.ntfy(f"OnScript watchdog: {len(failures)} alarm(s)", body + link,
                        priority="high").get("sent", False)
    notices_sent = sent
    if advisories:
        # Its own page, whatever --no-notify says about failures: nothing else pages a notice.
        body = "\n".join(f"- {f['detail']}" for f in advisories)
        notices_sent = ops.ntfy(f"OnScript watchdog: {len(advisories)} platform notice(s)",
                                body + link, priority="default").get("sent", False)
    if args.paged_notices:
        # Only a page that left counts as paged; an ntfy outage tries again on the next tick.
        save_paged_notices(args.paged_notices, paged,
                           result["alarms"] if notices_sent else [], now)

    # Exit 0 even when alarms fire: the probe did its job, and the page has already been sent. A
    # non-zero exit here would trip the workflow's own `if: failure()` dead-man and page a SECOND
    # time for one incident. The job goes red only when the watchdog ITSELF breaks, which is the
    # one condition its in-job dead-man is there to report. One alert per failure mode.
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
