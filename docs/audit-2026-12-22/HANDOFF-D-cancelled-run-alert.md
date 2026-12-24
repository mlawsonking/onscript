# Cancelled-run alert (2026-12-23). Handoff

Branch `claude/cancelled-run-alert`, cut from origin/main `84ec4fc8`. One draft PR. Worktree:
`.claude/worktrees/cancelled-run-alert`.

## Conclusion

A cancelled collect, assemble or post job now runs its own alert step and pages at once. Before,
the step was `if: failure()`, which GitHub evaluates false for a cancelled job.

## The incident

RUN A #313 (run id 51312269534, scheduled, head `52a656c2`) started 10:42:37 UTC on 2026-12-23.
`RUN A collect` finished at 11:30:18. The next step, `Redact the release payload`, had redacted
four carriers when the log records `##[error]The operation was canceled.` at 11:40:08 UTC
(5:40 AM Central). Every later step, the dead-man included, shows `skipped`. The job record closes
at 11:46:08 and the run at 11:46:41 (5:46 AM Central). The watchdog paged at its 19:24 UTC tick.

What cancelled it: the log does not say. It shows only the line above. What the record rules out:

- Not the job timeout: 57 minutes used of `timeout-minutes: 240`, and no "exceeded the maximum
  execution time" line.
- Not the concurrency group: `cancel-in-progress` is false, which only ever displaces a pending
  run, and no other run in `onscript-pipeline` was created between 01:34 and 12:33 UTC.
- Not a lost runner: "Post job cleanup" and "Cleaning up orphan processes" ran in order, and
  the log has no shutdown-signal line.

That leaves a cancel request from a person or a tool with access (the Actions page, `gh run
cancel`, the API), or one from GitHub's side. The API does not record who cancelled a run. The
repository's audit log, if the plan has one, would; only Michael can read it.

No published day was lost: the cancel landed before the release upload and the commit, and RUN B
#338 at 12:33 UTC and RUN C #306 completed normally and committed 2026-12-23. The collect itself
was not repeated until the next scheduled RUN A.

## What changed

- `.github/workflows/collect.yml`, `assemble.yml`, `post.yml`: the dead-man step is
  `if: failure() || cancelled()`, receives `JOB_STATUS: ${{ job.status }}`, and titles the page
  `... CANCELLED` or `... FAILED`. The FAILED titles are unchanged.
- `tests/test_cancelled_run_alert.py` (5 tests) and `tests/fixtures/run_a_313_cancelled_job.json`
  (the run's own job record from the GitHub API). The tests pin what the real run recorded,
  evaluate each workflow's condition for cancelled, failure and success, require the dead-man to
  be the last step, and, on a POSIX host, execute each alert script against a fake curl.
- `docs/07-OPERATIONS.md` P12 and `docs/37-ENGINEERING-DISCIPLINE.md` rule 14: one paragraph and
  one bullet. Both are drafts for Michael's review like the rest of the PR.

## What it costs

- A cancel made on purpose now pages.
- A cancelled or failed run still shows up again at the watchdog's next tick, as failures always
  have: two pages for one run, hours apart.
- New scheduled-workflow behaviour activates when this reaches main (docs/37 rule 14).

## Verified, and not

- Verified here: the five tests; the three alert scripts run under Git Bash with a fake curl and
  produce the CANCELLED and FAILED titles; the full hermetic suite, 1,530 passed, 1 failed, 6
  skipped. The one failure, `test_g1_alexandria_gpu_scripts::
  test_the_vector_store_never_points_into_the_repository`, fails identically on a clean worktree
  of main (a git worktree has no `data/state` junction to the data volume).
- Not verified: a live cancelled run. Nothing was dispatched or cancelled to test it. GitHub's
  documented behaviour is that a step whose condition includes `cancelled()` runs after a cancel.
  Whether it also runs when the job hits `timeout-minutes` is not proven here.
- Not covered by design: a runner that disappears runs no step. That case still waits for the
  watchdog. An outside listener (a `workflow_run` workflow) would close it and is not built.

## Decisions for Michael

1. Merge, and accept that deliberate cancels page.
2. Whether to add the outside listener for runs whose runner is lost.
3. Whether to look up who cancelled #313 in the audit log.
