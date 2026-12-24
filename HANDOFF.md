# HANDOFF (2026-12-24)

Start here, then CLAUDE.md. Per-topic notes: `docs/audit-2026-12-22/HANDOFF-A.md` to `HANDOFF-E`.

## State

- Main is 6a819b22 (PR 14). Its tests are green; `run-alert`, `incident-ledger`, `name-index` and
  `restore-drill` are active on it.
- One open draft: PR 15, branch `claude/same-surname-attribution`. Michael merges. PR 13 is his too.

- First live Incident ledger run (51651892133, after the 19:20Z watchdog): verdict ok, no incident opened.
- Restore drill 51633271558 on main: clean clone, both archives' checksums, 32 of 32 files restored
  identical, two rebuilds byte-identical. The privacy scan (step 5) was cut off by the 120-minute limit
  after 3 minutes, and that version sent no alert. PR 15 raises the limit and alerts. Rerun not done:
  a second dispatch was refused in this session.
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

1. After the merge: check the first assemble, then run `restore-drill.yml` once and read step 5.
2. Shards built before phrase ledger v3 are stale; rebuild with `alexandria-shards.yml`.
3. Jan 3: `name-index.yml` starts trying the 120th; the roster needs a refresh once upstream lists it (docs/07 P13).

## Waiting for Michael

Publishing corrections (drafts A, E, F, G and audit B's), installing the daily backup, Bluesky posting and the
event alarm, repository settings (required checks, private vulnerability reporting), sharing the case study,
PR 13, the guard's gaps, and the January threshold above. Do not ask for or print the salt.
