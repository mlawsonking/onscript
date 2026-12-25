# HANDOFF (2026-12-25)

Start here, then CLAUDE.md. Per-topic notes: `docs/audit-2026-12-22/HANDOFF-A.md` to `HANDOFF-E`.

## State

- Main is 6eaa4a0a (PR 15 merged 2026-12-25T05:23Z). All tests pass on it, the real-salt privacy ones included.
- Open drafts, both on main, Michael merges: PR 16 (stop linking to releases that name a masked person) and
  PR 17 (January phrase rule, phrase ledger v4, and the member list; needs a decision by January 3). PR 13 is his too.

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
  - Not fixed. Until it is, this drill fails, and so does the privacy check in `name-index.yml`. Fix: have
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

- **First days of the 120th Congress.** Once a party has 40 releases in a new Congress, any phrase in over
  5% of them is deleted from the whole ledger, 2026 history included (`phrases._df_share`). Twelve offices
  sharing one line by Jan 5 vanish. The fix changes a published threshold, so it is Michael's.
- "Most synchronized" ranks by independent sources and prints offices; on 23 of 205 lines another phrase had more.
- A thin day can publish once a collect and an upstream push follow its end (`readiness.day_closed`).
- A one-word opening before a dash is still cut. Text after a mid-release `###` is dropped (4 counts, one low).
- Masked records keep their original address and an unkeyed id (audit check 4).
- 116/118: rebuilt from the source archive as of 2026-07-12, both match today's data exactly (159,341 and
  61,899 rows, same order). July's fingerprints differ for a reason that died with the X: drive.

## Next

1. Fix the bill-title table above, then rerun `restore-drill.yml`. (The first scheduled runs on 6eaa4a0a were
   checked on December 25: collect, assemble, post and watchdog all green, 0 alarms; ledger v3 refreshed 2,376
   phrase pages, 842 with changed data, none added or removed; every link to Susan Collins's, Tim Kennedy's and
   John Kennedy's official sites in the day and evidence files carries the right member.)
2. Shards are stale. Rebuild with `alexandria-shards.yml` after PR 17 is decided, so it runs once.
3. Jan 3: `name-index.yml` starts trying the 120th; the roster needs a refresh once upstream lists it (docs/07 P13).

## Waiting for Michael

Publishing corrections (drafts A, E, F, G and audit B's), installing the daily backup, Bluesky posting and the
event alarm, repository settings (required checks, private vulnerability reporting), sharing the case study,
PR 13, the guard's gaps, and the January threshold above. Do not ask for or print the salt.
