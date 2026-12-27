# HANDOFF (2026-12-26)

Start here, then CLAUDE.md. Per-topic notes: `docs/audit-2026-12-22/HANDOFF-A.md` to `HANDOFF-E`.

## State

- Main is 650d3771 (PR 19 merged 2026-12-27 11:09 CT). PR 20 merged into PR 19's branch, not main, so its change is
  in **PR 21** (`claude/names-by-day`, base main). Then **the shared-letter PR** (`claude/shared-letters`, base main,
  built on PR 21). Michael merges, in that order. Never base a PR on another PR's branch again. PR 13 is his too.
- Shared-letter PR, all three approved by Michael 2026-12-27: near-identical letters count as one source at 60%
  of the shorter text's eight-word runs (`document_families.shared_letters`, families v4); the home page says some
  offices post late; three old day records lose a masked release's address. Correction drafts J5 and J6 are ready,
  not published. About 520 of 2,370 phrase pages fall under three sources; those keep their numbers and carry a
  note (`no_longer_tracked`, `NO_LONGER_TRACKED_NOTE`, wording not yet seen by Michael). After the first run, check
  that note and the counts on a few pages. The rule changes source counts, so **rebuild the shards once, after this PR merges.**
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
- Next, in order: PR 21, the shared-letter PR, the first run on both, then the one shard rebuild.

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
