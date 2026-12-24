# Audit 2026-12-22, job A: counts and phrase pages. Handoff

Branch `claude/audit-a-counts`, cut from origin/main `21a07cfd`. One draft PR. The shared
root `HANDOFF.md` is deliberately not edited: three audit PRs run in parallel and would
conflict there. Fold this note into it when the PR merges.

## Conclusion

The printed counts were low for two code reasons, both confirmed on real days:

1. **Support came from excerpts, not full text.** `cluster_day` counted only releases that
   had an extracted fragment in the phrase's cluster. `extract.py` keeps at most 5 fragments
   per release, and 161 of 168 Democratic releases on 2026-12-17 were at that cap. Every
   release the count missed on 2026-12-17 D and 2026-12-11 R was at the cap.
2. **Apostrophe typography split phrases.** The tokenizer treats `president's` and
   `president’s` as different words. Three of the 19 offices on 2026-12-17 used the straight
   form.

A third effect is not a bug: statements that arrive after the day is assembled. The audit's
19 and 10 differ from the 19 and 9 below only by that: 10 is the count with a release that
arrived after assembly.

## What was built

- `pipeline/cluster.py`: support for each candidate phrase is every statement of the
  party-day whose full text carries it (`support_index` / `support_for`, apostrophes folded).
  `member_count` is now distinct offices. Receipts still come only from extracted fragments.
- `pipeline/boilerplate.py`, `pipeline/contracts.py`: `fold_token` folds ’ and ‘ to '; gram
  containment and occurrence offsets use it.
- `pipeline/verify.py`: new check `office_quorum` (fewer than 3 distinct offices carry the
  key: refused). The unit quorum (joint releases count once) stays. The support-count and
  claim-invariant checks compare the printed number with offices.
- `pipeline/run_assemble.py`: receipts must come from 3 different offices (one office is
  never cited twice). Office-quorum refusals log as `REJECT_OFFICE_QUORUM`.
- `pipeline/build.py`: every existing phrase page is rewritten from the ledger on each run,
  not only the ones surfaced that day. Pages whose phrase left the ledger are counted and
  left alone.
- `pipeline/phrase_evidence.py`: evidence counts only units the page's ledger row counted
  (`ledger_counted`), carries `page_counts`, and is skipped for phrases absent from the ledger.
- Tests: `tests/test_audit_a_real_days.py` + `tests/fixtures/audit_a_real_days.json`
  (real days, pinned at `21a07cfd`); a new `office_quorum` mutation probe; three existing
  tests updated to the office definition, each still asserting the unit quorum.
- `scripts/audit_2026_12_22/`: read-only reproduction scripts. Set `AUDIT_A_STATE` to a
  folder with `statements.jsonl.gz`, `extractions.jsonl` and `ledger.json` extracted from the
  data-latest `state.tar.gz`.

Three named numbers: **offices** (distinct bioguides), **releases** (`counts.publications`,
the schema key is unchanged), **families** (document families). Units (joint release = one)
remain the quorum unit and are stored as `counts.support_units`.

## Source used

The 2026-12-21 copy of the public `data-latest` release (privacy-redacted; sha256 verified),
extracted to scratch. `raw` and `state` on the data drive are empty. Day records and phrase
pages are the committed files at `21a07cfd`.

## Numbers and how to reproduce them

`PY` = the miniconda python. `S` = `$AUDIT_A_STATE`.

| Finding | Number | Command |
|---|---|---|
| 2026-12-17 D printed | 12 | `PY scripts/audit_2026_12_22/a_repro_day.py . 2026-12-17 D` |
| same, offices from full text before assembly, folded / unfolded | 19 / 16 | `PY scripts/audit_2026_12_22/a_apos.py . 2026-12-17 D "to the president’s desk"` |
| 2026-12-11 R printed / full text before assembly / all | 3 / 9 / 10 | `PY scripts/audit_2026_12_22/a_repro_day.py . 2026-12-11 R` |
| Evidence records with a party count above the page peak | 372 of 2,383 | `PY scripts/audit_2026_12_22/a_explore.py .` |
| Old-format "First recorded" pages / later than earliest use | 276 / 95 (unfolded), checker 96 unfolded, 99 folded; audit said 100 | `PY scripts/audit_2026_12_22/a_first_seen_audit.py . data/derived committed` |
| Scratch rebuild: evidence above page peak / page_counts != row | 0 / 0 (2,254 pages rebuilt, 217 absent from ledger) | `PY scripts/audit_2026_12_22/a_rebuild_and_recount.py . OUT` |
| Scratch rebuild: old-format "First recorded" pages left / late | 194 / 89, all on the 217 pages absent from the ledger (rebuilt pages: 0) | `PY scripts/audit_2026_12_22/a_first_seen_audit.py . OUT rebuilt` |
| Scratch rebuild: rebuilt pages whose ledger first date is later than a use in the release text | 53 of 2,254 | same, then compare `all_late` with unchanged files |
| Replay: claims / days | 290 / 81 | `PY scripts/audit_2026_12_22/a_replay.py . replay_new.json` |
| Replay: count changes | 198 on 62 days (172 up, 26 down); 137 in daily lines | same |
| Replay: refused by the new rule only | 3 (09-17 D, 10-15 D, 11-20 D) | `PY scripts/audit_2026_12_22/a_replay_old.py MAIN replay_new.json replay_final.json` (MAIN = a checkout of `21a07cfd`) |
| Replay: already failing the old rule on today's statements | 18 | same |

The rebuild recount is salt-free, so it counts units with a URL but cannot apply privacy
suppression; it is an upper bound on evidence counts. That is why it reads zero above the
page peak as a bound, not as the CI number.

## Tests

- `tests/test_audit_a_real_days.py`: 9 salt-free tests fail 8 of 9 on `21a07cfd` code
  and pass 9 of 9 here (the 12-11 R repro test passes on both: it pins the published
  number and the full-text count, which the old `canonical_claim` also computes).
  2 tests need the salt (`test_salt_cluster_day_counts_2026_12_17_d_from_full_text`,
  `test_salt_build_one_is_bound_to_the_ledger_row`).
- Full suite `PY tests/run_tests.py`: branch 1,220 passed, 158 failed; `21a07cfd` 1,211 passed,
  156 failed. Of the branch failures 152 are PRIVACY_SALT (150 on main plus the 2 new salt
  tests) and 6 fail identically on main. No test that passes on main fails here.

## Safe defaults taken

- Printed number = offices; the unit quorum is kept, so no claim gains publication.
- The 5-fragment extract cap is unchanged: it still limits which phrases are discovered
  and which excerpts can be receipts. Lifting it changes extraction cache identity.
- Ledger keys and slugs are not apostrophe-folded (would split or merge existing pages).
- 217 pages whose phrase left the ledger keep their file and get no evidence.
- `REJECT_OFFICE_QUORUM` is not counted as quorum-short in the drop-rate measure.
- Published days and committed data are not rewritten; the corrections entry is a draft.

## Update 2026-12-23: brought up to date with main

- Merged origin/main `84ec4fc8` into the branch (no conflicts).
- `tests/test_claim_binding.py::test_joint_release_counts_once_in_the_support_set` failed after
  the merge. Not a code defect: the test still asserted the unit count (3) as the printed number.
  It had never run on this branch before, because it needs the privacy list and main's hermetic
  mode arrived with the merge. Under the ruling "N of us counts offices" the fixture's printed
  number is 4 (offices A, B, C, D; A and B share one joint release). The test now asserts 4
  offices, keeps the separate check that support units are 3 (`joint:lands`, C, D), reads both
  from the claim contract (`counts.offices`, `counts.support_units`), and asserts the verifier
  refuses the unit count as the printed count.
- Hermetic suite, `PY tests/run_tests.py --hermetic`, on this branch after the merge: 1,536
  passed, 1 failed, 6 skipped. The one failure,
  `test_g1_alexandria_gpu_scripts::test_the_vector_store_never_points_into_the_repository`, fails
  the same way on a clean worktree of main `84ec4fc8` (1,525 passed, 1 failed, 6 skipped): a git
  worktree has no `data/state` junction to the data volume. It is a property of where the suite
  ran, not of this branch. Salt-gated tests were not run (the salt is only in GitHub).
- Still open: decisions 2 to 6 below. Nothing merged, published or rewritten.

## Decisions for Michael

1. Accept offices as the printed number (the daily line wording "N of us" fits offices). **RULED 2026-12-23 by Michael: "N of us counts offices."** Said in another session and relayed here with his words quoted. It settles this item only: no merge, correction or page rewrite is approved by it.
2. Publish `CORRECTIONS-DRAFT-A.md` (rerun the replay first).
3. The next bot run will rewrite about 1,940 phrase pages (stale series) and change 441
   peaks. Expect a large data commit.
4. Whether to lift the 5-fragment cap and fold apostrophes in ledger keys (separate work).
5. Whether `REJECT_OFFICE_QUORUM` belongs in the verifier drop rate.
6. What to do with the 217 pages whose phrase left the ledger (keep, mark, or retire).

## Overlaps

- PR #3 `shard-roster-collapse` (alexandria.py): no shared files. Same idea in a different
  place (a joint release counts once in Alexandria shards; here a joint release counts once
  as a unit while each office is counted for the printed number). Either merge order works;
  merge #3 first if you want the shard counts settled before the daily ones change.
- Audit B (#6) and Audit C (#5): only sibling files in `docs/audit-2026-12-22/`. No code overlap.
- PR #4 and close-reading-kit: no shared files.
- The unpushed cloud fix branch: its "site wording" may touch `pipeline/site.py`; this PR
  does not edit `site.py`, but the meaning of the number it renders changes. Its "tests on
  every change" will run the new test file.

## Unverified

- The 2 salt tests have not run anywhere.
- The replay counts (198, 62, 137, 21) were not recomputed by an independent checker.
- First use is NOT fully fixed against the source text. After the rebuild, every rebuilt
  page prints the ledger's first date with lane and corpus start, and its peak and evidence
  agree. But 53 of 2,254 rebuilt pages carry a ledger first date later than a lane-1 release
  in the 2026-12-21 release text that uses the phrase (for example "under current law":
  page 2025-01-08, text 2025-01-06). The ledger tokenizer does split those sentences the
  same way; the remaining candidates are held person spans (needs the salt to test) or a
  ledger built from text that differs from the redacted release. Not established. The 217
  pages absent from the ledger (89 of them still print a late old-format date) are left as
  they are: deleting or blanking a permanent page is Michael's call.
