# DRAFT corrections entry (party totals, 2026-12-25). NOT PUBLISHED.

Nothing reads this file. Publishing it is Michael's decision, after the roster refresh in the same pull
request is merged. Add the days from 2026-12-24 to the merge, which print the same Republican total.

Proposed fields (schema_version 3): category `stale-reference`, or the closest category the schema
accepts; severity `minor`; status `open`; detected_at `2026-12-25`; affected_days: 2026-12-03, 12-04,
12-06, 12-07, 12-08, 12-09, 12-10, 12-11, 12-14, 12-21, 12-22, 12-23.

## Proposed description

On twelve December days, pages printed a party total one office too high. From December 3 to 14 the
Democratic total read 262 where the source we use now gives 261: it ends Rep. Jimmy Gomez's term on
December 3. From December 21 to 23 the Republican total read 273 where it now gives 272: it ends Rep.
Lauren Boebert's term on December 21. Our copy of that source was dated November 22. No count of
offices using a phrase changes, only the number beside it. The largest effect on a share is under
one twentieth of a percentage point.

## Proposed resolution

The member list was refreshed to the source's 2026-12-25 version. Published days are not rewritten.

## Method

Eligible offices per party and day, committed `data/derived/symmetry` totals against the refreshed
`date-effective-roster.json` (revision 822fa5b). December 5, 12 and 13 had the same stale total but their
pages print none. Largest count printed beside a stale total: 25 of 262 (D, December 11) and 8 of 273
(R, December 23); the shares move by at most 0.04 percentage points.
