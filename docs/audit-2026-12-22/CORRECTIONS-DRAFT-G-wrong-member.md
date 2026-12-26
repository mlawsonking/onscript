# DRAFT corrections entry (releases credited to the wrong member, 2026-12-24). NOT PUBLISHED.

Nothing reads this file. Publishing it is Michael's decision. Rerun the numbers on the day it is
published: the phrase pages rebuild themselves after the fix merges, the day records do not.

Proposed fields (schema_version 3): category `misattribution`, severity `major` (a named person, and
in one case the wrong party), status `open`, detected_at `2026-12-24`, affected_days: `2026-09-15`,
`2026-11-10`, and the other 24 days whose tables name a wrong first user.

## Proposed description

The archive we read our press releases from filed some releases under another member with the same
surname, and we copied the label. Senator Susan Collins's (R-ME) releases were credited to
Representative Mike Collins (R-GA), and Representative Tim Kennedy's (D-NY) to Senator John Kennedy
(R-LA). The Republican Daily Line of 2026-09-15 and the Democratic Daily Line of 2026-11-10 said "an
important step" was first recorded from Mike Collins (R-GA). It was in a release of Susan Collins's
dated 2025-01-02. The day tables of 26 days named a wrong first user in 27 rows, 21 phrase pages did
the same, and 28 receipts on 28 phrase pages carried the wrong name: 18 Collins and 10 Kennedy.

## Measured again on 2026-12-26, after the fix ran

All 798 releases on the two official sites now carry the right member (592 Collins, 206 Kennedy). Three phrase
pages, no longer in the ledger, still name the wrong first user: `08f15573b22921a1`, `694363d44a4f28b5` and
`b555b6371751d041`. The day records, which are not rewritten, hold 30 distinct wrong rows on 28 days. Use these
two numbers. The review's 16 pages counted links before the fix and draft G's 21 counted first users; both are
history now.

## Proposed resolution

A release is now credited to the member whose official site it is on, when the label upstream gave it
cannot be right (`pipeline/attribution.py`). Phrase pages and tables rebuild with the right names.
Published day records and posts are not rewritten.

## What moves on the live pages after the fix

Measured by building the phrase ledger twice over the same records, with and without the correction
(statements 2025-01-01 to 2026-12-22, 95,364 releases): on the 2,382 phrase pages found in both, 19
change their first use, 467 change at least one day's party count, and 23 change a peak, by one. 135
releases move from the Republican to the Democratic total. No printed "N of us" changes: no published
day's own releases include a wrong label.

## Unit, denominator and method

Releases. 512 of the 95,683 records in the 2026-12-24 `data-latest` state archive (377 Collins, 135
Kennedy); 1,197 of 716,545 raw records since 2001 (977 and 220). Published places were found by
matching the first-use statement id of every day row and phrase page, and the source address of every
evidence receipt, against those 512. The third line that names Mike Collins, 2026-07-17, is correct:
that release is his own. The source archive has not been told.
