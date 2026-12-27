# HANDOFF (2026-12-27)

Start here, then CLAUDE.md. Per-topic notes: `docs/audit-2026-12-22/HANDOFF-A.md` to `HANDOFF-E`.

## State

- Main is ba5a5972: PRs 22 (shared letters), 24 (hold a day until the source updates) and 25 (masked releases lose
  their addresses) merged 2026-12-27. PR 13 is Michael's. Never base a PR on another PR's branch.
- Check after the first collect and assemble on ba5a5972: the alarm notice step (`EVENT_ALARM_NOTICE` is on since
  2026-12-27 21:18Z), the time PR 25's one full reread takes, the note and counts on a few phrase pages that fell
  under three sources (`no_longer_tracked`), the home page wording, the masked records in the release. Do not rerun
  the restore drill before that collect. Then rebuild the shards once, on Michael's yes.
- Required tests: this PR adds `scripts/push_main.py`; the order of steps is docs/07 P15. The key and the rule are
  not in place. Michael approved the rule only after this merges and the daily jobs are seen to work with the key.
- Daily encrypted backup: installed on the operator machine 2026-12-27 from PR 26 (`claude/backup-ssh-warning`),
  daily at 13:17 Central. Merge PR 26 so the repository matches what is installed.
- Restore drill 52051970070 on main 53f7a806 (2026-12-27 03:40Z to 05:45Z, on Michael's order): **passed.**
  Clean clone, both checksums, 32 of 32 files restored identical, two rebuilds byte-identical. Step 5, the
  privacy scan: 66 files checked, 0 occurrences.
- First morning run on 53f7a806 (December 27, collect 52096143540, assemble 52104851663, post 52105120865, all
  green): the nine phrase pages PR 18 corrects show the expected counts, and each live page is byte-identical
  to main. They are the only phrase pages that changed.
- Masked names on the site: none found. The real-salt sweep of `site/public` passed on 53f7a806 (tests run
  52046401119). It does not rerun after a data commit. Since then 16 site files changed, and they add no word the
  swept site did not already hold (one hash fragment aside). 0 mask labels, 0 masked addresses in `site/public`.
- The home page says "Publication delayed": December 25 holds 0 releases so far, so it is held, as designed.

- First live Incident ledger run (51651892133, after the 19:20Z watchdog): verdict ok, no incident opened.
- Restore drill 51735612542 on main 6eaa4a0a (2026-12-25, approved by Michael): **failed at step 5, the
  privacy scan.** Steps 1 to 4 and 6 passed: clean clone, both checksums, 32 of 32 files restored identical,
  two rebuilds byte-identical (111 minutes). Step 5 finished in 9 minutes: 66 files scanned, 1 occurrence of a
  masked name form, in `data/reference/nomenclature/bill-titles-119.json`. `data/raw` and `data/state` are clean.
  - That file is committed in the public repository, not restored from the release. The form came in with the
    P14 refresh (842cde9d): the daily redaction counted 0 through December 24 12:41Z and 1 on December 25
    01:29Z. The manual refresh was built without the salt, so nothing checked it.
  - The table is not in the release archives (`state.tar.gz` takes only `roster.json` from `data/reference`), and
    the real-salt test of `site/public` passes. The daily run masks its own copy and keeps going.
  - Fixed in PR 18, and drill 52051970070 confirms it. How: have
    `nomenclature_build` leave out any title that carries an admitted form, then rebuild the table where the
    salt is (`name-index.yml`) and commit that. Do not look for the name by hand.
- Shard run 51634247132 (phrase ledger v2 plus the member fix): all 13 finished, verified and
  decrypted in `H:\onscript-data\alexandria\shard-artifacts\run-51634247132`, including 115, 116 and 119,
  which failed the time before. 116 has 159,341 statements and 118 has 61,899, the same as July.

## What PR 15 changes

1. `pipeline/attribution.py`: releases filed under the wrong same-surname member (977 Susan Collins, 220
   Tim Kennedy) go to the member whose official site they are on; unlabelled releases on a member's own
   site get that member. Raw files are untouched.
2. Counting. Phrase evidence needs three offices. Sentences are no longer cut at a hyphen or a dash after
   ordinary words, and no phrase spans a removed address. That is phrase ledger v3: it changes how about a
   quarter of releases are read, so phrase pages move when it first runs. Unit counts say "independent sources".
3. Incident ledger: closing an incident silences only what it showed. Roster expiry is its own check.
4. Watchdog: judges the schedule on scheduled runs; a degraded collect is an alarm. The dead-man steps of
   collect, assemble and post fail when ntfy refuses, so `run-alert` pages instead.
5. `release_state.py`: a data upload never deletes the only good copy.
6. Backup job: exit 45 for a damaged older set, 22 for a release under half the largest set held. With the
   primary lost it judges the size against the second copy and exits 40.
7. `name-index.yml`: every Congress from the 119th to the seated one; only govinfo's 404 is "not yet".
8. `restore-drill.yml`: 350 minutes, and a timeout pages.

## Known and not fixed

- A thin day can publish once a collect and an upstream push follow its end (`readiness.day_closed`).
- A one-word opening before a dash is still cut. Text after a mid-release `###` is dropped (4 counts, one low).
- Masked records keep their original address and an unkeyed id (audit check 4).
- 116/118: rebuilt from the source archive as of 2026-07-12, both match today's data exactly (159,341 and
  61,899 rows, same order). July's fingerprints differ for a reason that died with the X: drive.

## Next

1. Drill rerun: done, passed. (The first scheduled runs on 6eaa4a0a were
   checked on December 25: collect, assemble, post and watchdog all green, 0 alarms; ledger v3 refreshed 2,376
   phrase pages, 842 with changed data, none added or removed; every link to Susan Collins's, Tim Kennedy's and
   John Kennedy's official sites in the day and evidence files carries the right member.)
2. Shards are stale. Rebuild with `alexandria-shards.yml` after the capitalised-phrases PR is decided, so it runs once.
3. Jan 3: `name-index.yml` starts trying the 120th; the roster needs a refresh once upstream lists it (docs/07 P13).

## Waiting for Michael

Publishing corrections (drafts A, E, F, G and audit B's), installing the daily backup, Bluesky posting and the
event alarm, repository settings (required checks, private vulnerability reporting), sharing the case study,
PR 13 and the guard's gaps. Do not ask for or print the salt.
