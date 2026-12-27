# DRAFT corrections entry (name index refresh, 2026-12-23). NOT PUBLISHED.

2026-12-26: the tables were rebuilt again with the privacy list (run 51966094676). No published item changes
class against the December 23 tables, so the text below stands. If it is published after that merge, the
version in its resolution is 2026-12-26.

Nothing reads this file. Publishing it is Michael's decision. On release, set `status`, the date fields and the
resolution's first sentence, append the entry to `data/reference/corrections.json`, and move
`corrections-count.json` by one. Only 2026-12-15 is listed as affected, because it is the only day whose
Daily Line or post printed a reclassified phrase; the others are described in the text.

```json
{
  "schema_version": 3,
  "correction_id": "corr-2026-12-23-name-index-snapshot-stale",
  "severity": "minor",
  "category": "stale-reference-snapshot",
  "status": "open",
  "affected_days": [
    "2026-12-15"
  ],
  "logged": "2026-12-23",
  "day": "2026-12-15",
  "detected_at": "2026-12-23",
  "acknowledged_at": null,
  "contained_at": null,
  "corrected_at": null,
  "closed_at": null,
  "original_url": "https://onscript.news/day/2026-12-15.html",
  "corrected_url": null,
  "detection_method": "The bill-and-committee name index was rebuilt from govinfo BILLSTATUS (congress 119, fetched 2026-12-23) and the congress-legislators committee files, and its verdicts were measured over the production corpus of 95,128 statements. Every talking point, most synchronized phrase, posted line, synchronized-phrase row, party-column row, duet and current weekly Unison pick published from 2026-07-27 to 2026-12-21 was then checked against the old and the new table.",
  "root_cause": "The table that separates official bill and committee names from shared messages is a dated snapshot. The copy in use was built on 2026-11-23. A phrase first shared after that date has no measurement in it, so it was treated as a message even when it was part of a bill's name, and bills titled after that date were absent from it.",
  "description": "On 2026-12-15 the Republican Daily Line and its post carried \"Access to Critical Breakthrough Products\" as a shared message. The refreshed table classes that phrase as part of a bill's official name, the Ensuring Patient Access to Critical Breakthrough Products Act. The bill was already in the November snapshot; the phrase had no measurement there. On the same day the Democratic record listed \"health care extenders and improvement\", from the Health Care Extenders and Improvement Act (H.R. 11321), as a message, but the Daily Line and the post did not print it. On 2026-12-11 the day page's repeated-phrase tables showed \"11270 the farm food\", from the Farm, Food, and National Security Act, as an ordinary phrase. One further phrase, \"epstein files transparency act ii\" on 2026-12-17, had already been kept out of the Republican Daily Line for another reason. No other published selection changes, and no published item loses an official-name class it had. The counts and the phrases are otherwise correct; only their classification was wrong.",
  "resolution": "PENDING RELEASE. The name index is rebuilt from the official records fetched 2026-12-23 and measured on the production corpus. Day records already published are not rewritten. The name index version moves from 2026-11-23 to 2026-12-23."
}
```
