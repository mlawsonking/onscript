# DRAFT corrections entry (capitalised phrases, 2026-12-26). NOT PUBLISHED.

Nothing reads this file. Publishing it is Michael's decision, and only after the counting change is merged.

Proposed fields (schema_version 3): category `mislabeled-measure`, severity `major`, status `open`, detected_at
`2026-12-25`, affected_days: every published day from 2026-06-30 to the merge.

## Proposed description

Our phrase counts left out capitalized uses. Two or more capitalized words in a row may be a private person's
name, so we hold them back from display, and that hold also removed them from the counts. "the farm bill" is
printed with a peak of 9 independent sources; the count is 40. "the Epstein files" is printed with 48; it is 66.
On 145 of 2,376 phrase pages the peak was wrong, on 896 at least one day's count was, and 74 gave a first date
that was too late. The methodology page did not say so.

## Proposed resolution

The hold now decides only what may be shown. Phrase pages rebuild with full counts. Published day records and
posts are not rewritten.

## Method

Every lane-1 release in the 2026-12-26 `data-latest` archive (56,683 D, 38,439 R, 462 I), counted both ways by
the ledger's own tokenizer. The private-name list was not available, so uses touching it were not removed.
