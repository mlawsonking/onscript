# Audit C handoff: backup and recovery (2026-12-22)

Branch `claude/audit-c-backup-recovery`, one draft PR. This note deliberately does not edit the
root `HANDOFF.md`: three audit PRs (A, B, C) run in parallel and would conflict there. Fold this
note into it when merging.

## What was built

1. **Daily encrypted copy** (`scripts/ops/daily-backup/`). A Task Scheduler job for the operator
   machine. Each day it downloads the public `data-latest` release, refuses it unless each asset
   matches its published `.sha256` (retrying, because the two assets are republished about an hour
   apart), encrypts both assets, verifies the new set fully, sends a second copy to the media server
   over the outbound SSH already in use, verifies it on that disk, and only then applies 14 daily +
   12 monthly retention at each location. Every failure exits non-zero and writes `STATUS.json`.
   - Format: OpenSSL `enc` compatible (AES-256-CBC, PBKDF2-HMAC-SHA256, 600,000 iterations),
     implemented with .NET, so restore needs nothing installed: stock Windows PowerShell 5.1, or
     `openssl` on any Linux or Mac.
   - Set folder `YYYY-MM-DD`: `raw.tar.gz.enc`, `state.tar.gz.enc`, `MANIFEST.json`,
     `MANIFEST.json.enc`, `SHA256SUMS`. The restore tools travel in `_restore-tools` beside the sets.
   - Restore guide: `scripts/ops/daily-backup/RESTORE.md`.
2. **Salt-free restore drill.** `python scripts/quarterly_restore_drill.py <assets> --salt-free`
   runs steps 1 to 4 anywhere and reports `complete: false`, naming steps 5 and 6. Without the flag
   and without the salt it refuses before touching anything. New dispatch-only workflow
   `.github/workflows/restore-drill.yml` runs all six steps in CI. README and docs/32 corrected.
3. **Heartbeat that reports failure.** `watchdog.yml` now pings `<url>/fail` when the job failed,
   the probe left no result, or the probe found alarms. A new step
   (`scripts/ops/incident_ledger.py`) opens one GitHub issue per incident and repeats the ntfy page
   every day until a person closes the issue.

## Update 2026-12-23: conflicts with main resolved

Merged origin/main `84ec4fc8`. Three files conflicted; both sides are kept.

- `README.md`, `docs/32-RELEASE-PROVENANCE.md`: main's "what anyone can run / what needs the
  salt" layout stands. The salt-free drill command joined the first list; the drill table and the
  daily-backup pointer follow main's text. This branch's sentence that the operator's append-only
  archive "is not rewritten" was dropped: main records that the archive was lost with the drive on
  2026-11-30.
- `.github/workflows/watchdog.yml`: the conflict was not only textual. Main's
  `test_watchdog_notices` asserts the workflow holds no write permission; this branch's ledger
  needed `issues: write` in it. Neither test was weakened. The ledger moved to a new workflow,
  `.github/workflows/incident-ledger.yml`, which runs after every completed watchdog run
  (`workflow_run`), asserts the trigger by file path and branch, fetches the probe's result from
  that run's `watchdog-result` artifact, and holds the one `issues: write`. The watchdog keeps
  main's notices probe and record, plus this branch's `--no-notify --result-json` and the
  verdict-carrying heartbeat. The ledger assertions in `test_h1_external_heartbeat` and
  `test_c_incident_ledger` moved to the new file with the same strength.
- Second semantic clash, fixed in `pipeline/watchdog.py`: with `--no-notify` the probe never
  recorded a platform notice as paged, so every notice would have alarmed on every tick and the
  ledger would have opened an incident for a deprecation warning. New flag
  `--page-notices-directly`: the probe pages each new notice itself, once, records it, and lists
  it under `advisories` in the result; `alarms` there are failures only. Without the flag nothing
  changes. Tests: `tests/test_c_ledger_split.py` (6).
- Costs of the split: the ledger now depends on a second workflow starting and on an artifact
  hand-off (a lost artifact reads as a failure, the safe direction); it pages a minute or so
  later than an in-job step; the trigger can only match the watchdog's display name, so a rename
  needs both places updated (the path assertion fails loudly if not).
- Not run live, and it cannot be from a branch: `incident-ledger.yml`, the artifact hand-off and
  the notices page are unproven until this is on main. First watchdog tick after merge: confirm
  an "Incident ledger" run appears and prints a verdict.
- Hermetic suite after the merge: 1,547 passed, 1 failed, 6 skipped. The one failure,
  `test_g1_alexandria_gpu_scripts::test_the_vector_store_never_points_into_the_repository`, fails
  identically on a clean worktree of main (no `data/state` junction in a git worktree).
- The backup job is still not installed. Nothing was dispatched.

Decision for Michael: keep the ledger as its own workflow (the default taken), or put it back in
the watchdog job, which means allowing `issues: write` there and changing main's test.

## The one install line (after this PR is merged and the main checkout is pulled)

Press Win+R, paste, Enter:

    powershell -NoProfile -ExecutionPolicy Bypass -File "%USERPROFILE%\projects\polispeak\scripts\ops\daily-backup\Install-DailyBackup.ps1"

What it does: copies the job to `<data root>\_admin\daily-backup`; creates the key
`<data root>\_admin\keys\daily-backup.key` if absent (never printed, never replaced, readable only by
the owner); writes `settings.json`; finds the media server from the Syncthing config (the other
device of folder `onscript-offmachine`); checks SSH works without a prompt; registers the task
"OnScript data-latest daily encrypted copy" daily at 13:17 (runs when logged on, catches up after a
missed run, 3-hour limit); starts it once. It does not touch the weekly task, Syncthing, or anything
already in the data root. The installer has NOT been run (by instruction): it is parse-checked only.

The second copy goes to `D:\Backups\OnScript-daily` on the media server, deliberately outside the
Syncthing receive-only folder `D:\Backups\OnScript`: a receive-only folder treats files it did not
receive as local changes, and "Revert Local Changes" would delete them. Retention there is the job's
own, not Syncthing's trash can, which keeps deleted versions but never prunes on a 14 + 12 schedule.

## The weekly task: recommendation

Keep "OnScript data-latest weekly copy" as it is for now. It is an unencrypted copy of a public
release, does not depend on the new key, and never deletes; it is the fallback if the key is lost.
It has never run yet (first run Monday 2026-12-28). Revisit after the daily job has run green for
14 days. Cost of keeping it: about 0.36 GB a week, about 19 GB a year, which it never prunes.

## How to restore, step by step

1. Get the key (`daily-backup.key`) from where you keep it (see below).
2. On any Windows computer, open a new Windows PowerShell window, go to the `_restore-tools` folder
   of either location, and run:
   `powershell -NoProfile -ExecutionPolicy Bypass -File .\Restore-OnScriptBackup.ps1 -KeyFile <key> -OutDir <empty folder>`
3. Exit 0 means both archives were restored and match the hashes the release published that day.
   The output folder holds `raw.tar.gz`, `state.tar.gz` and their `.sha256` files, exactly the two
   `data-latest` assets.
4. To rebuild: clone the repository, put those four files in a folder, run
   `python scripts/quarterly_restore_drill.py <folder> --salt-free` to prove they restore cleanly,
   then run the full rebuild in CI (`restore-drill.yml`), because it needs the salt.

## What the drill proves, and what it does not

Proves, on any computer: a clean clone; each asset matches its published `.sha256`; the allowlisted
restore; every restored file is byte-identical to its archive member, with one restored-tree
SHA-256. Measured: 32 files, 1,246,459,938 bytes, 32.8 s, tree SHA-256
`40eca3db64bd5c4955097d4bb9bfd40f950bbef42be6b9cb82b0d4f8a1021ff9`.

Needs the salt, so CI only: step 5 `python -m pipeline.redact --check data/raw data/state
data/reference`, step 6 `python pipeline/rebuild.py` (twice, byte-identical). Both were run here
without the salt and fail closed with `PrivacyGateError`, as designed. The CI workflow has not run.

Does not prove: that the published release itself is complete or current (the job warns when the
release has not changed for 3 sets); anything about Michael's pristine append-only archive, which is
not in the release.

## Safe defaults taken

- Second copy outside the Syncthing folder, over existing outbound SSH; no new inbound port.
- Retention counts sets, not calendar days, so gaps never shrink history; monthly = newest set of
  each of the 12 most recent months that have one; at most 5 deletions per run.
- No pruning anywhere until both locations hold a verified set for today; a future-dated set or a
  clock that went backwards refuses the prune; a damaged older set is kept and not counted.
- A damaged set for today is moved aside as `<date>.bad-HHmmss`, never deleted automatically.
- Ack = closing the incident issue (two taps from the ntfy notification). Incident issues are public
  because the repository is public; they contain check names and run links only.
- The healthcheck `/fail` URL follows the healthchecks.io convention.

## Open items

- Install the job (one line above). The real encrypted second copy cannot exist until then: the
  "restore from the second copy alone" proof was done on a simulated second-copy folder in scratch.
- Dispatch `restore-drill.yml` once after merge to prove steps 5 and 6.
- The watchdog and ledger changes activate when merged; they were not run live. Confirm the
  heartbeat monitor accepts `/fail`.
- The daily job has no off-machine alert of its own: failure shows in `STATUS.json` and in Task
  Scheduler's last result. A later step could have the watchdog read a published status.
- Possible overlap: a planned "safe transfers" change to release upload code (branch not created yet
  at the time of writing) would touch the release this job copies; the asset names and `.sha256`
  sidecars must stay as they are.

## Where keys and secrets live (locations only)

- Backup key: `<data root>\_admin\keys\daily-backup.key` on the operator machine (created by the
  installer). Proposed default: immediately store a copy in the password manager as a secure note,
  and nowhere in the repository or the Syncthing share. Without the key no copy can be read; the
  weekly unencrypted copy is the fallback.
- `PRIVACY_SALT`, `NTFY_TOPIC`, `HEALTHCHECK_PING_URL`: GitHub Actions secrets only.
- SSH to the media server: the operator's existing key in the user profile; nothing new.
