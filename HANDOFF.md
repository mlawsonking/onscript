# HANDOFF (2027-01-01)

Start here, then CLAUDE.md. Per-topic notes: `docs/audit-2026-12-22/HANDOFF-A.md` to `HANDOFF-E`.

## Corrections and expansion (started 2026-12-30)

Michael's order: publish all corrections, then build out the site with everything we can defend. He merges; nothing
below is on until he says so. This section describes branches, so check GitHub for what has merged. PRs 32 and 33 merged
2027-01-01. **Merge order for the rest: 34, 37, 35, 36.** PRs 38, 39 and 40 can merge at any time, 40 before January 3 if
possible. All seven merged together in a trial: whole suite green (1,847 tests), flags off.

- **Corrections**, branch `claude/corrections-2026-12`. Fifteen new entries (18 to 32), from drafts A and E to J and the
  essay drafts, each rerun on the 2026-12-30 data. Entry text: `docs/corrections-2026-12/entries/`. Machine output:
  `docs/corrections-2026-12/*.json`. Scripts: `scripts/corrections_2026_12/`. After editing an entry, run
  `merge_entries.py` there, then the tests. Never edit `data/reference/corrections.json` by hand for these.
  - Two essays carry dated corrections. `scripts/audit_b/essay_source.py` reads the essays as audited (commit e2f6dd9ea),
    so the December 22 audit still reruns.
  - Code: correction notes match claims by id, not position; "nothing else was shared" sentences are cut more widely, and
    a line that would lose a finding falls back to the template; the home-page note no longer says "the next morning".
**PRs 32 to 40 are all merged (2027-01-01).** The three new features below are still off.

- **Constitution v1.3**, PR 33. Article II needs three members for every claim, so any page about one member needs this
  amendment first. Merged, so the amendment is in force. It switches nothing on.
- **First uses and what the counts leave out**, PR 34. Its correction is
  entry 33 (`docs/corrections-2026-12/entries/33-first-recorded-office.json`), counted through the December 30 lines. Lines
  published before the merge reached the nightly job can add to it: rerun `scripts/count_first_use_claims.py --rows` after the
  first assemble on the merged code, and if the counts moved, change the entry, run `merge_entries.py` and open a new PR.
  New phrases stay "not checked" until `scripts/build_earlier_use.py --old H:/onscript-data/raw/congress-press` is run on
  Michael's machine (2 minutes). Last run 2027-01-01: 3,155 phrases, 0 not checked.
- **Built, checked by a separate checker, merged, flag off**: member pages, PR 35 (`member_pages`); words beside
  votes, PR 36 (`words_beside_votes`); search, PR 37 (`member_search`; its phrase-search half is live on merge).
  Before a flag goes on, its built pages must pass the real privacy list, which only Actions holds. The tests on main do not
  build these pages. PR 41 adds a job that does ("Dark pages check", started by hand after the merge). Member pages also wait
  for Michael's word that they read fairly. PR 42 makes the votes pages say that the gaps are uneven between the parties.
  - Votes: every graded sample, failed ones included, is in `evaluation/votes/`. A rule change that adds matches needs a new
    sample. Do not reuse PR 13's matcher or its rates.
  - Member pages have no first-use section: about 123 entries survived honest rules, 104 of them one news day's shared wording.
- **Days published sooner**, PR 38. The morning collect waits for the source's daily update (up to 150 minutes, and it runs
  anyway when the wait fails), and only a push that changes release data closes a day. Replayed on 15 real mornings.
- **Agent guard**, PR 39. 26 of 119 probes got no decision before, 8 after. The guard loads only when a session starts inside this
  repository. Sessions started elsewhere on Michael's computer run it through a hook in Michael's own Claude settings (`~/.claude/hooks/onscript-guard.sh`,
  2027-01-01), for calls that mention polispeak or onscript. Other computers do not have that hook.
- **Why party totals are missing**, PR 40. One plain line on each day page from January 3 until the member list is refreshed.
- **Then and now**, branch `claude/then-and-now` (`then_and_now`), not pushed. 15 of 90 pairs are left out (6 D, 9 R) on Michael's
  decision of 2027-01-01, because one release backs a bill and the other only opposes one. 75 are left (45 D, 29 R, 1 I), and every
  page says so. Review pages and the work folder: `H:/onscript-data/evidence/then-and-now-2026-12-31/`; sent to him
  2027-01-01. Michael must review each published pair (docs/05 H7). It needs an Actions job for the real build. No such job exists.
- **One counting fix, recommended after January 3**, with one dated correction showing before and after by party: releases
  counted twice (at least 190 D, 250 R), stored text that is a website box or another item (393 D, 36 R), text after "###"
  (about 650 D and 96 R lose over 50 words, much of it footers), and the apostrophe fault in correction 25. PR 34 discloses
  the first three. Do not match releases to members by surname in a web address: it can name the wrong person.
- **Next layer study**, branches `claude/next-layer-study` and `claude/explained-votes-study`. Both stay on Michael's computer:
  never push them.

## The 16 production checks, scored 2027-01-01

12 pass, 2 fail, 2 in part.

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Counts are right | Pass | Daily Lines of December 24 to 30 recounted from the release text. Every release total and lead phrase count matches; each extra office comes from a release that arrived after the line was written |
| 2 | Three offices per claim | Pass | Same recount. The lowest lead count is 3 |
| 3 | Exact quotes | Pass | November 1 to December 30: 795 quotes and 870 recorded positions match the text. 1 position could not be checked, its release is gone |
| 4 | Private names stay hidden | Pass | The tests with the real list passed on main (run 53191872102). 0 masks in published files |
| 5 | Tests block a merge | Pass | Rule 30744832 is on |
| 6 | The suite passes on a clean computer | Pass | GitHub, main and PRs 34 to 40 |
| 7 | A restore works | Pass | Drill of 2026-12-27. Not repeated: a rerun needs Michael's yes |
| 8 | One lost copy is survivable | Pass | Today's set has the same checksums in both places |
| 9 | A failed upload keeps the good copy | Pass | Tests only (`test_public_archive`, `test_release_transfer`) |
| 10 | Failures reach Michael | Pass | Issue 23 is open and paged on December 31. What is left in it is the member list |
| 11 | 40 clean days | **Fail** | Restarted December 23. Earliest pass: about February 1 |
| 12 | Every day within 24 hours | **Fail** | December: 23 of 30. Since December 14: 15 of 17 (the 25th took 44.5 hours, the 26th 33.7). PR 38 is the fix |
| 13 | Ready for January | Part | Rehearsed. Needs the member list and real January days |
| 14 | Limits on agents | Part | PR 39; the parent-folder gap is covered on Michael's computer only |
| 15 | Hostile text and secrets | Pass | 2,868 published pages hold only the two known scripts and no script links. Escaping tests pass. No key-shaped strings on main |
| 16 | Cost is known | Pass | $0.16 to $0.38 a month, July to December |

## State

- PRs 22, 24, 25, 26 and 27 merged 2026-12-27, PRs 28 and 29 on 2026-12-28 (code at ed949b14). PR 13 is Michael's. Never base a PR on another
  PR's branch.
- First run on that code: collect 52185935664, assemble 52202275228, post 52202557930, all green. Checked:
  - Masked releases: all 121 in `state.tar.gz` have a withheld address, all distinct, no name beside a mask. The one
    full reread took 17 minutes. `site/public` and `data/derived` hold 0 masks and 0 withheld addresses.
  - Phrase pages: 712 of 2,594 are no longer tracked, numbers untouched, note live (218 had already left the ledger).
    142 peaks rose, because capitalised uses count since PR 19 ("the farm bill" 9 to 40). 40 pages recounted from the
    source text on their peak day: all right. A page can exceed the office count by its own definition: an office
    that used the phrase alone and in a shared letter is two sources.
  - Seven live pages equal main. `LATE_POSTING_NOTE` shows only when the home page carries the previous day.
  - The alarm step judged 4 days. Whether it sent a notice is not in the log, on purpose.
- Shard rebuild: run 52246765348 (2026-12-28, 07:19Z to 10:29Z, on Michael's yes for that one run): all 13 built, privacy
  scan 0, hashes match, decrypted to `H:\onscript-data\alexandria\shard-artifacts\run-52246765348`.
  - Against run 51634247132: same releases (the 119th has 15 more), 2,147,725 phrases before, 954,125 now. 1,203,009
    dropped, 9,409 added; of the 944,716 kept, 234,778 peaks fell and 38,906 rose.
  - The drop follows the new counting rules. On their old best day, 537,273 dropped phrases had fewer than three offices
    and 632,666 came in blocks of 20 or more from the same releases (shared letters). 33,070 (2.7%) fit neither test.
  - The 107th to 111th hold 94 to 608 releases each and no phrases. The 116th used 14.8 GB of memory, close to the
    runner's limit.
- A restore drill rerun still needs Michael's yes.
- Recount of every day through this code: 918 of 918 "N of us" claims match. 12 of the 16 production checks pass; 11
  (40 clean days, restarted December 23) and 12 (days within 24 hours) fail; 13 and 14 in part. Check 5 (tests block a
  merge) passes since the rule went on; the recount itself was not repeated for that.
- Required tests: **the rule is on** since 2026-12-28 22:24Z (ruleset `require-tests`, 30744832, check `hermetic`). A pull
  request cannot merge into main until that check passes. Only a deploy key passes the rule, and "onscript daily push"
  (secret `DAILY_PUSH_KEY`) is the only one.
  - First jobs with the rule on, all green, each logged "pushed to main with the daily push key": collect 52434048273,
    assemble 52444020031, post 52444315590 (2026-12-29 UTC). "Bypassed rule violations" in those logs is expected.
  - If a job later says nothing was pushed: docs/07 P15 step 5.
- Daily encrypted backup: installed on the operator machine 2026-12-27, daily at 13:17 Central, both copies verified,
  test restore matched the release. A second copy of the key exists off the operator machine.
- Restore drill 52051970070 on main 53f7a806 (2026-12-27 03:40Z to 05:45Z, on Michael's order): **passed.**
  Clean clone, both checksums, 32 of 32 files restored identical, two rebuilds byte-identical. Step 5, the
  privacy scan: 66 files checked, 0 occurrences.
- First morning run on 53f7a806 (December 27, collect 52096143540, assemble 52104851663, post 52105120865, all
  green): the nine phrase pages PR 18 corrects show the expected counts, and each live page is byte-identical
  to main. They are the only phrase pages that changed.
- Masked names on the site: none found. The real-salt sweep of `site/public` passed on 53f7a806 (tests run
  52046401119). It does not rerun after a data commit. Since then 16 site files changed, and they add no word the
  swept site did not already hold (one hash fragment aside). 0 mask labels, 0 masked addresses in `site/public`.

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
- Previous shard run 51634247132 (phrase ledger v2 plus the member fix): all 13 finished, verified and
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

- Phrase pages treat straight and curly apostrophes as different: 16 of 1,882 tracked pages show a peak that is too low
  ("i'm proud to" 6, would be 29). Entry 25 discloses it. The fix is a new phrase-ledger version.
- One filler page on grijalva.house.gov dated 2025-01-03 is credited to a member whose term began later.
- Releases before 2025 also carry wrong Kennedy labels in the raw archive (85). Whether any raw-based essay used them is
  unchecked.
- A thin day can publish once a collect and an upstream push follow its end (`readiness.day_closed`). PR 38 narrows this to
  pushes that change release data.
- A one-word opening before a dash is still cut. Text after a mid-release `###` is dropped (4 counts, one low).
- Masked records keep their original address and an unkeyed id (audit check 4).
- 116/118: rebuilt from the source archive as of 2026-07-12, both match today's data exactly (159,341 and
  61,899 rows, same order). July's fingerprints differ for a reason that died with the X: drive.

## Next

1. Drill rerun: done, passed. (The first scheduled runs on 6eaa4a0a were
   checked on December 25: collect, assemble, post and watchdog all green, 0 alarms; ledger v3 refreshed 2,376
   phrase pages, 842 with changed data, none added or removed; every link to Susan Collins's, Tim Kennedy's and
   John Kennedy's official sites in the day and evidence files carries the right member.)
2. Shards: rebuilt 2026-12-28 (see State).
3. Jan 3: `name-index.yml` starts trying the 120th; the roster needs a refresh once upstream lists it (docs/07 P13).
4. January rehearsal, 2026-12-29, on main a387e466 (last January's releases moved forward 728 days, synthetic privacy list,
   no network, model off): December 31 to January 5 collected, assembled and rendered with no error. Party totals drop out
   from January 3 as designed. It found one weak result: "the 120th Congress" led lines as a message. Fixed by
   `eligibility._names_only_a_congress` (surface-eligibility-v4). Not rehearsed: the model's own wording, posting, and
   whether each day waits for its full count (tests cover that).
5. `attribution.correct` stops at the roster horizon, so from January 3 until the roster refresh it no longer moves a release
   off a wrong same-surname label. Upstream fixed both known labels in April 2026, so nothing is wrong today.

## Waiting for Michael

PRs 41 and 42, each feature flag, Bluesky posting, private vulnerability reporting, sharing the case study,
PR 13, and the then-and-now pairs. Do not ask for or print the salt.
