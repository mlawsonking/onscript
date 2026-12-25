"""Did a finished pipeline run already page for itself?

The dead-man step at the end of collect, assemble and post pages when the job fails or is cancelled.
A runner that is lost runs no more steps, and a run that dies before its job exists has none, so
neither can page. The step also fails when ntfy refuses the page (it does not swallow the error), so
an undelivered page counts as no page. GitHub still closes the run, and run-alert.yml then asks this script, on a
different runner, whether the dead-man step ran.

Exit 0 and print `quiet` when the run succeeded or its dead-man step completed; otherwise print
`page: <reason>`. Anything unreadable pages: silence has to be earned. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HEALTHY = {"success", "skipped", "neutral"}


def verdict(conclusion: str, jobs) -> str:
    if conclusion in HEALTHY:
        return "quiet"
    if not isinstance(jobs, list):
        return f"page: run ended {conclusion or 'with no conclusion'} and its job record is unreadable"
    if not jobs:
        return f"page: run ended {conclusion} before any job started"
    for job in jobs:
        if job.get("conclusion") in HEALTHY:
            continue
        steps = [s for s in job.get("steps") or [] if str(s.get("name", "")).startswith("Dead-man")]
        if not any(s.get("conclusion") == "success" for s in steps):
            return f"page: job {job.get('name')} ended {job.get('conclusion')} and its own alert never ran"
    return "quiet"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--conclusion", required=True)
    parser.add_argument("--jobs-json", type=Path, required=True)
    args = parser.parse_args()
    try:
        jobs = json.loads(args.jobs_json.read_text(encoding="utf-8")).get("jobs")
    except (OSError, ValueError, AttributeError):
        jobs = None
    print(verdict(args.conclusion, jobs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
