# DRAFT corrections entry (top phrase office counts, 2026-12-24). NOT PUBLISHED.

Nothing reads this file. Publishing it is Michael's decision. It can be one entry with
`CORRECTIONS-DRAFT-A.md`, which covers the claims; this covers the sentence after them. Rerun the
numbers on the day it is published.

Proposed fields (schema_version 3): category `mislabeled-measure`, severity `minor`, status `open`,
detected_at `2026-12-24`, affected_days: the 85 days the recount lists.

## Proposed description

From 2026-06-30 to 2026-12-22 the sentence "Our most synchronized phrase, used by N of us" counted
independent sources, where a joint release counts once, not every office that used the phrase. We
recounted all 183 such lines on 112 days against the statements we now hold. Counted as distinct
offices, 107 lines on 85 days print a different number: 106 higher and 1 lower. On 2026-12-16 the
Democratic line said 13 members used "the 120th congress"; 21 offices had. The largest gap is
2026-07-15, Democrats, 32 against 43. Every phrase was still used by at least 3 offices. The same
number appeared in the Bluesky line "Most synchronized" and in the day tables.

## Proposed resolution

The sentence, the post and the day tables count offices. If the 2026-12-26 pull request is merged, the
sentence also names the listed phrase the most offices used (draft J, item 2); the table order is unchanged. Published days are not rewritten.

## Unit, denominator and method

Offices (distinct bioguides) in lane-1, non-syndicated statements of that party and day whose text
carries the phrase, by the ledger's tokenizer with apostrophes folded. Source: the 2026-12-24
`data-latest` state archive. Person-span holding was off in this recount, because it needs the salt,
so a count could differ slightly from the live run's.
