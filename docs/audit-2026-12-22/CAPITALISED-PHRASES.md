# Counting capitalised uses (finding 2, 2026-12-26)

**Decision for Michael.** Count every use of a phrase that may be listed, and leave the 5% rule reading what it
reads today. No page is lost. The stricter reading of the 5% rule is the alternative below.

## The problem

Two capitalised words in a row may be a private person's name, so the engine held them, and the hold removed
them from the counts as well. "the Trump administration's plan" counted; "the Trump Administration's plan" did not.

## The rule in this branch (phrase ledger v5)

- **Shown:** a phrase is listed for a party on a day only with three sources that used it where it cannot be a
  name. Unchanged.
- **Counted:** once listed, every use counts. A use that touches a name we withhold never counts, and neither
  does one beside a mask label.

## Peaks, whole archive to December 26

Independent sources on the busiest day. Of 2,376 phrase pages, 145 peaks change (median +2, largest +44), 896
have some day's count change, and 74 get an earlier first date.

| Phrase | Now | After |
|---|---|---|
| and national security | 17 | 61 |
| the farm bill | 9 | 40 |
| the trump administration's | 12 | 40 |
| the epstein files | 48 | 66 |
| the working families | 3 | 26 |
| the 119th congress | 67 | 81 |

## Real days, top of each party's table

178 published days were replayed over the archive as held now, so "now" can differ from what a page printed.
177 of 356 party tables change: 258 rows come in, 258 go out, and 155 rows that stay get a higher count.

| Day | Now | After |
|---|---|---|
| Dec 11 D | farm food and 32, the farm food 28, food assistance for 21 | and national security 35, farm food and 32, the farm bill 32 |
| Dec 11 R | farm food and 39, the farm food 37, farmers and ranchers 22 | and national security 42, farm food and 39, the farm food 37 |
| Dec 17 D | the president's desk 17, now heads to 16 | the epstein files 20 (was 10), the president's desk 17 |
| Dec 17 R | now heads to 20, desk to be signed into law 18 | the same |
| Dec 23 D | million in federal 7, look forward to working 6 | the trump administration's 10, the 119th congress 8 |
| Dec 23 R | farm food and 8, the farm food 7 | the farm food 8, farm food and 8 |

## The cost

- **Pieces of official names rise.** "and national security" on December 11 is mostly the title of the Farm, Food,
  and National Security Act. The name index does not class it as a name, because over the whole Congress only
  15% of its releases use it that way. It would be named as both parties' most synchronized phrase that day.
  Fixed by the section below, "A name judged by the day".
- The day tables and phrase pages move once, on the first run. The Deep Archive shards need one rebuild.

## The alternative

If the 5% rule also counted every use, 28 more phrases would be deleted. Most are senators' names and titles.
Five have pages today: "the trump administration's" (11.2%), "ranking member of" (11.5%), "member of the house"
(6.6%), "the house of representatives" (5.8%) and "health education labor and pensions help" (5.2%).

## Methodology text (in this branch, live only after a merge)

> Two or more capitalized words in a row may be a private person's name. A phrase is listed for a party on a day
> only when at least three independent sources in that party used it where it cannot be part of such a name. Once
> it is listed, every use is counted, capitalized or not. Uses that touch a name we withhold are never counted.
> The test for stock wording, a phrase in more than 5% of one party's releases in a Congress, counts only the
> uses that cannot be a name.

## A name judged by the day (separate draft, on top of this one)

**Decision for Michael: merge it with or right after the ledger change.** It removes the cost above and touches
nothing else in the replay.

A phrase cannot be a party's most synchronized phrase when at least 80% of that day's releases using it, both
parties together, use it only inside an official name. That is the existing 80% rule with one day as the corpus,
added to the whole-Congress rule. The phrase stays in the tables with its count.

Same 178 days, 356 party-days, of which 253 name a phrase. Four change and none loses its phrase:

| Day | Before (offices) | Name that day | After (offices) |
|---|---|---|---|
| Dec 11 D | and national security 35 | 68 of 77 releases | bipartisan farm bill 25 |
| Dec 11 R | and national security 42 | 68 of 77 releases | farmers and ranchers 22 |
| Dec 18 D | and national security 26 | 45 of 51 releases | the president's desk 14 |
| Dec 18 R | and national security 21 | 45 of 51 releases | farmers and ranchers 17 |

- Any cutoff from 68% to 88% gives the same four. The next closest picks are "bill into law" (4 of 6) and
  "of america's veterans" (12 of 19), and both stay.
- **Limit:** "and national security" still tops both parties' tables on December 11, because tables list names.
- **Limit:** the replay used the name index of December 26. A bill whose title is not in the index yet is not caught.
- Only the Daily Line and the post use the day rule. Trend lists still use the whole-Congress rule.
