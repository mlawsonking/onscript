# HANDOFF (2026-12-24)

Start here, then CLAUDE.md. Per-topic notes: `docs/audit-2026-12-22/HANDOFF-A.md` to `HANDOFF-E`.

## State

- Main: PR 7 (office counts) merged as b313eefa; the first full cycle after it finished green.
- Spot check of the rewritten phrase pages passed: on all 2,550 pages peak, first use and series agree;
  all 2,330 evidence records sit on the peak day; 60 pages recounted from source had no unexplained gap.
- Open drafts 6, 5, 4, 3, 11, 12 are tested and mergeable. A session's merge was refused by its
  permission check on 2026-12-24, so Michael merges, or allows it.
- Branch `claude/production-gaps` contains all six, in that order, plus the work below. Merging its
  pull request lands all of them at once.

## Added on this branch

1. Top phrase: "used by N of us" now counts offices (`phrases.attach_offices`), in the line, the post, the
   day tables, the CSV and the feed. It printed ledger units, against the 2026-12-23 ruling. At least 3
   offices are now required. Ranking still uses units. Day records gain `offices` and `office_counts`;
   older records lack them and still show units, including in the CSV's `observed_offices` column.
2. Phrase pages say "independent sources", which is what their number counts, instead of "members".
3. All four GitHub actions moved to their Node 24 releases, pinned by commit.
4. `run-alert.yml`: pages when a run's own alert never ran (lost runner, or no job at all).
5. `name-index.yml`: rebuilds the bill-name table on the 1st and 15th, privacy-checks it, leaves an artifact.

## Not run live

Items 3 to 5, the incident ledger, and `restore-drill.yml` steps 5 and 6. Nothing here can be exercised
from a branch except checkout and setup-python, which the tests workflow uses.

## Next

1. After the merge: confirm the first Incident ledger run prints a verdict; run `restore-drill.yml` once;
   rebuild the shards with `alexandria-shards.yml` and explain the 116/118 mismatch with July.
2. Rerun the 16 checks (brief D in the production-grade plan) on merged main, with a second checker.
3. The name-index job builds congress 119 only. The 120th begins 2027-01-03; decide 119 plus 120 before then.

## Waiting for Michael

Publishing corrections (A, E, F and audit B's), installing the daily backup, Bluesky posting and the event
alarm, repository settings, sharing the case study, PR 13. Do not ask for or print the salt.
