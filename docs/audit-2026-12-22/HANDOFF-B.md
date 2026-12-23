# HANDOFF B: independent recompute of every essay figure (audit 2026-12-22)

Branch `claude/audit-b-historical-numbers`. This note is deliberately separate from the root
`HANDOFF.md`, which was not edited: three parallel audit PRs would conflict on it.

## Result

The essays print 1,430 numbers. 1,016 are not figures (dates, citation dates, ordinals, units,
parameters, axis ticks). Of the **414 figures**:

- **228 match**
  - 191 recomputed from the monthly files
  - 24 recomputed from the committed day records
  - 13 are registration constants checked against the registration file
- **10 differ**: see `b/DRAFT-CORRECTIONS.md`
- **176 cannot be recomputed**, each with its reason in `b/RESULTS.md`

## The one command

```
C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/run_all.py           # about 25 minutes
C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/run_all.py --reuse   # seconds, reuses b/recomputed
C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/test_audit_b.py      # cheap checks, no data needed
```

The full run reads the monthly files under `ONSCRIPT_DATA_ROOT`, which defaults to `H:/onscript-data`. It writes:

- `b/numbers.json`
- `b/recomputed/*.json|log`
- `b/results.json`
- `b/RESULTS.md`
- `b/INVENTORY.md`
- `b/stated_sources.json`

Exit status 1 means at least one number is unclassified.

## What was built (`scripts/audit_b/`)

None of these modules imports from `pipeline/` or from other `scripts/` modules. All use the standard library only.

- `corpus.py`: an independent reader for the monthly files, including the July snapshot rule.
- `extract_numbers.py`: builds the inventory of every number in `content/essays`, including the figure SVGs.
- One script per essay, each printing every figure it can recompute; `--json` writes the output to a file:
  - `essay_friday_night_dump.py`
  - `essay_president_naming.py`
  - `essay_provenance_seam.py`
  - `essay_great_intensification.py`
  - `essay_self_audit.py`
  - `essay_graveyard_2026.py`
  - `essay_retrospective_2026.py`: reads the committed day records, which are the essay's own stated source.
- `phrase_days.py`: phrase and burst helpers.
- `snapshot_probe.py`: shows how the July cutoff was found.
- `figure_map.py`: maps each figure to a recomputed key, or records why it is not a figure or cannot be recomputed. It also holds the tolerance rules.
- `run_all.py`: the runner.
- `test_audit_b.py`: cheap checks.

## Tolerance rules (from `figure_map.py`)

- Counts must match exactly.
- A printed decimal matches if the recomputed value rounds to it: within half a unit of the last printed place.
- An integer-printed ratio and an "about X percent" figure match if the value rounds to that integer.
- Bootstrap interval ends and placebo extremes have an absolute tolerance of 0.02. The placebo share has a tolerance of 2.0 points. These are resampling statistics, so the random stream differs between runs.

## Friday script

The S4.4 main scripts (pass 1 extract, pass 2 analyze) are **gone**. Nothing in `H:\onscript-data\drafts` contains them:

- `_recovery` and its manifest note that only the registration and the lane check were copied to the repo.
- A search of all drafts for `S4_4_pass` and `pass2_analyze` finds nothing.

`essay_friday_night_dump.py` was therefore **rebuilt from the registration**, `data/reference/search/s4_4-registration.json`. The script checks the registration's sha256 before running.

Disclosure: while working I saw the docstring of the committed `scripts/search/s4_4_lane_check.py`, which quotes the half-A lane counts. The rebuilt script does not import it.

## Data: what exists and what it covers

`raw/congress-press` on the data root holds 308 monthly files, 2001-01 to 2026-12. Four months are missing upstream: 2002-09 to 2002-11 and 2005-08.

These files were re-downloaded on 2026-12-22 by the night-1 rebuild. The data-root README, dated 12-21, still says raw is empty; it is stale.

The July snapshot is reconstructed as records collected by 2026-07-10. That cutoff reproduces the provenance-seam lane totals exactly:

| Lane | Records |
|---|---|
| legacy | 485,948 |
| scraper | 200,033 |
| page_html | 2,839 |

Text edited after July cannot be undone.

Not on disk: state, the per-Congress phrase shards, the phrase ledger, the CREC lane and the member roster. All were lost on 2026-11-30, and the night-1 rebuild ran without the roster. These gaps account for most of the cannot-recompute rows.

## Safe defaults taken (each disclosed)

1. **Snapshot cutoff.** July essays use records collected by 2026-07-10. The graveyard essay (S1.10a) uses 2026-11-13.
2. **Scraped lane.** The scraped lane is scraper + page_html wherever an essay predates the 2026-07-27 lane split. This covers president-naming, self-audit and the Friday lane check. The provenance seam itself shows the split.
3. **Friday hit rule and pre-2013 count.**
   - A hit is a non-overlapping match of the longest-first alternation.
   - The pre-2013 count uses the registration's any-length population: 2,321. With the 20-word filter it is 2,300.
4. **2013 coverage window.** Great-intensification's 2013 coverage counts from 2013-01-03, the start of Congress 113. This was found after the first run produced a 61-record gap, and it is disclosed in the script.
5. **Peak-day receipts.** These are distinct offices. The essay's unit key needs the roster.
6. **Senate offices, 2013-2016.** Printed 2. Marked cannot-recompute: the mirror's chamber field is unreliable (it gives 1 office; a lookup on any record gives 247).
7. **Items not recomputed by audit B.**
   - Phrase-evidence receipts: audit A's subject.
   - GitHub run counts.
   - Readiness replay.
8. **No essay was edited.** Corrections are a draft only.

## Independent checks (sonnet subagents, own throwaway code, not shown audit B's values)

**Checker A** re-extracted every number from the essays without seeing the inventory. Its list was identical to audit B's except one token, the "11" in "2026-11-04..11". Audit B's extractor misses it; it is a date fragment, so not a figure.

**Checker B1** (Friday) confirmed every value it recomputed:

- 2,321 and 2,300
- leave-one-out min/max 0.8371 / 0.8862 / 0.9294 / 1.0034
- holiday ratio 1.2847
- length quartiles 0.7809 / 1.1045
- half-A other-lane rows 24,913 + 578
- half-B scraped positive-control ratio 1.7493

**Checker B2** confirmed:

- 674,970 and 91,065
- 640,404 releases and 286,882,667 words
- 1.1576 and 3.09
- 4,691 / 405
- 54.05% / 48.38%
- 72,470 / 501 and 37,363
- 45 / 32 / 61 offices
- 39 offices in 2022-W23
- S1.10a: 12 valid years, 8 supporting, 10 and 8
- 276 / 169

**One dispute:** "nomination of judge" on 2020-09-26. Audit B counts 28 offices (essay 28). The checker counts 29. The checker matched substrings, so "nomination of judges" counts; audit B matches whole tokens. Unresolved; the row stays a match under audit B's rule.

Placebo extremes were not independently checked.

## Not run here

- No test or step needs the privacy salt. No member name is printed by any audit B script.
- The repo suite `tests/run_tests.py` was not run in full. The new test file is not registered in it.

## Update 2026-12-23: brought up to date with main, essay gate repaired

- Merged origin/main `84ec4fc8` into the branch (no conflicts).
- `tests/test_s74_8_essay_gate.py::test_load_essays_is_the_only_reader_of_the_essays_tree` failed
  after the merge. Real finding: `extract_numbers.py` and `run_all.py` listed and read the essays
  folder themselves, and seven more scripts named it in a docstring. The test is unchanged.
- Fix: new `scripts/audit_b/essay_source.py` is the audit's only source of essay text. It calls
  `pipeline.site.load_essays(product_day="2026-12-22")`, the one gated reader, and takes the figure
  folder from `site.essay_figures_dir()`. The audit no longer opens the tree, so there is no second
  reader and no second publication path. The gate day is the audit's own date, passed explicitly:
  an essay dated after it is not loaded and not audited, as the site would not have shown it.
- Cost, stated plainly: audit B said it imports nothing from `pipeline/`. It now imports
  `pipeline.site` in that one module, for essay text only. The recompute code (`corpus.py` and the
  seven essay scripts) still shares no logic with the pipeline. Importing `site` prints a
  "ROSTER EMPTY" notice on stderr in a checkout with no restored roster; it is harmless here.
- Limitation: `load_essays` skips a malformed essay file silently, so the audit would not see one.
  The gate test file's own checks cover committed essays.
- Checked: `PY -I scripts/audit_b/test_audit_b.py` 3 passed (numbers.json byte-identical to the
  committed copy); `PY -I scripts/audit_b/run_all.py --reuse` reproduces 228 match, 10 differ, 176
  cannot be recomputed, 1,016 not a figure, and rewrote no committed report. The seven recompute
  scripts were not rerun (only their docstrings changed).
- Hermetic suite on this branch after the merge: 1,525 passed, 1 failed, 6 skipped. The one
  failure, `test_g1_alexandria_gpu_scripts::test_the_vector_store_never_points_into_the_repository`,
  fails identically on a clean worktree of main `84ec4fc8`: a git worktree has no `data/state`
  junction to the data volume. Salt-gated tests were not run.

## Decisions for Michael

1. Whether any of the 10 differences in `b/DRAFT-CORRECTIONS.md` becomes a correction. The recommendation is:
   - Correct the Friday leave-one-out range, holiday ratio and quartile range.
   - Do not correct the placebo extremes or the one-word total.
   - Hold the 43 offices until the roster returns.
2. Whether to restore the member roster. It would let the unit-key figures be recomputed: the 43, and the Senate count of 2.
3. Whether the stale data-root README should be updated (raw is no longer empty).
