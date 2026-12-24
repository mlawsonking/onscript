# DRAFT corrections entry (audit 2026-12-22, job A). NOT PUBLISHED.

This file is a draft for Michael. Nothing reads it: it is not in
`data/reference/corrections.json`, the corrections page or the feed. Publishing it is
Michael's decision. The text follows the house voice of the existing entries; the numbers
are from the replay described in `HANDOFF-A.md` and must be rerun on the day it is published,
because statements that arrive late can move them.

Proposed fields (schema_version 3): category `mislabeled-measure`, severity `minor`,
status `open`, detected_at `2026-12-22`, affected_days: the 62 days listed by
`scripts/audit_2026_12_22/a_replay.py`.

## Proposed description

From 2026-06-30 to 2026-12-21 the number in each claim ("N of us carried ...") counted
the releases that happened to keep a matching excerpt, not every office whose release used
the phrase. Our excerpt step keeps at most five excerpts from each release, so a long
release that used the phrase after its fifth excerpt was left out. Releases that wrote an
apostrophe as ' rather than ’ were also treated as using a different phrase. On 2026-12-17
the Democratic claim "to the president’s desk" printed 12; 19 offices had used it in
releases we held when the day was assembled. On 2026-12-11 the Republican claim "the house
of representatives" printed 3; 9 offices had used it.

We replayed all 290 published claims on 81 days against the statements we now hold.
Counted as distinct offices, 198 claims on 62 days print a different number: 172 higher and
26 lower. 137 of the 198 appear in a daily line. Most of the 26 lower numbers are June and
July claims that counted signatories of joint letters separately.

The three-source rule now means three different offices, and three receipts from three
different offices. Under that rule three published claims would have been withheld:
2026-09-17 Democrats ("chris van hollen and angela") and 2026-10-15 Democrats ("we write to
express"), where only two offices had a matching excerpt to cite, and 2026-11-20 Democrats
("in the house of representatives"), which two offices used. Eighteen further claims, fifteen
of them from 2026-07-14 to 2026-07-21 and the others on 2026-07-27 and 2026-08-03, already fail the earlier three-source check
when replayed against today's statements, including 2026-07-27 Democrats ("ron wyden and
jeff merkley", two offices).

Published days are not rewritten. From the next run the daily number counts offices, and
phrase pages, their peak and their evidence are rebuilt from the same record.
