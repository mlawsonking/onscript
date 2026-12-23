# HANDOFF E: bill-and-committee name index refresh (docs/07 P14), 2026-12-23

Branch `claude/nomenclature-refresh-2026-12`, cut from main 84ec4fc8. Draft; merging it is a release (docs/27).

## Result

| Measure (congress 119) | 2026-11-23 | 2026-12-23 |
|---|---|---|
| Bill names | 15,502 | 16,061 (+559, none removed) |
| Bills parsed | 20,197 | 21,004 |
| Committee names | 1,097 | 1,097 (unchanged) |
| Statements measured | 91,200 | 95,128 |
| Phrases with a verdict | 14,828 | 15,552 |
| Phrases classed as official names (ratio at least 0.8) | 9,646 | 10,097 (+468, -17) |

The 17 losses are all below the ratio on newer statements; no phrase lost its measurement.

Published items from 2026-07-27 to 2026-12-21 whose class changes: 7, all from message to official name.
One was printed: "access to critical breakthrough products" (2026-12-15, Republican Daily Line and post).
Item counts by surface are in the script output. `CORRECTIONS-DRAFT-E-name-index.md` holds the draft entry.

## How it was built

- Corpus: `state.tar.gz` from the `data-latest` release, checksum matched, statements through 2026-12-21.
- Mirror: empty folder, so every bill file and committee file was fetched new on 2026-12-23.
- The first run died with its session in verdict pass 1, after both name tables were written. The verdict pass
  was rerun alone with `--skip-bills --skip-committees` on those tables and finished with exit 0.
- Working files (not in git): `H:\onscript-data\drafts\staged\P14-2026-12-23` (`old`, `mirror`, `build.log`,
  `build-verdicts.log`, `diff.json`, `calibration.json`).

## Reproduce

`scripts/nomenclature_refresh_diff.py --old <folder with the three old tables>`; the old tables are
`git show 84ec4fc8:data/reference/nomenclature/<file>`. Replaying the November refresh gives that session's
recorded results: 8 talking points, 4 posted, 3 party-column rows, the same five days.

## Left for Michael

1. Release or not, and when (docs/27). The index version in the dark concordance and awards data moves on the
   next assembly; those files were not regenerated here.
2. Publish the corrections entry, or edit it first.
3. The table went stale again within 22 days. Decide whether P14 runs on a schedule.

Not done: published day pages were not rewritten, and nothing was regenerated under `site/public` or `data/derived`.
