# The 5% rule in the first weeks of a Congress (2026-12-25)

**Decision for Michael.** The published 5% cap stays. What changes is when a new Congress may use it: after
10,000 releases in all, and 200 from the group being judged. Today it is 40 from the group.

## The problem

A phrase in more than 5% of one party's releases in a Congress is treated as stock wording and deleted
from the whole ledger, earlier years included. Forty releases is one busy day, so on January 3 a real shared
message can pass 5% within hours.

## Measured on four real Januaries

The first three months of 2019, 2021, 2023 and 2025 were replayed day by day. A deletion is *wrong* when the
phrase ends that Congress under 5%. A phrase-day is one phrase wrongly missing on one day.

| Rule (Congress, group) | Wrong phrase-days | 2019 | 2021 | 2023 | 2025 |
|---|---|---|---|---|---|
| none, 40 (today) | 11,765 | 278 phrases | 154 | 187 | 284 |
| none, 1,000 | 2,632 | 32 | 12 | 18 | 17 |
| none, 5,000 | 553 | 12 | 0 | 0 | 9 |
| 10,000, 40 | 2,992 | 21 | 0 | 0 | 111 |
| **10,000, 200** | **700** | **17** | **0** | **0** | **9** |
| 15,000, 200 | 235 | 13 | 0 | 0 | 0 |

Today's rule deleted "the 25th amendment" and "removed from office" in January 2021, "the government shutdown"
and "reopen the government" in 2019, and "a hiring freeze" in 2025.

## Why this pair

- 94% fewer wrong phrase-days than today.
- A group minimum of 5,000 scores better but breaks today's pages. The 462 releases by Independents would stop
  counting, 58 stock phrases such as "earlier this year" would return, and they would have led a party on 75
  party-days since June 30.
- With 10,000 and 200 the groups that vote today still vote, so the current ledger does not change.
- Both parties start on the same day.
- 15,000 scores better inside the window, but no year except 2019 reaches it by March 31, so the replay cannot
  show what happens when it does.

## What it does not fix

- A message loud enough to stay over 5% past 10,000 releases is still deleted. In 2019 that is "the government
  shutdown", from February 12.
- At 2025's pace the test starts in early March. Stock phrases new to that Congress stay visible until then: at
  most ten a year in the replays, such as "newest members of congress". Older ones are still held by the 119th.
- Archive shards for the 107th to 112th Congresses (94 to 847 releases each) would no longer drop anything.

## Limits of the measurement

"Wrong" is judged against ledgers built with the earlier ledger version. The replay ran without the real
privacy list. January 2027 may be louder or quieter than these four.

## DRAFT public wording for the methodology page. NOT PUBLISHED.

The page does not describe this rule today. Proposed paragraph, under "What OnScript measures":

> **Stock phrases.** A phrase that appears in more than 5% of a party's releases in one Congress is treated as
> stock wording, such as "the American people", and left out. A new Congress applies this test only after
> 10,000 releases in all and 200 from the group being tested. Before that a real shared message can pass 5%
> simply because few releases exist. The same limits apply to every party.

Example checked 2026-12-26 on the 119th Congress so far (56,683 D and 38,439 R releases): "the American people"
is in 14.3% of D and 10.7% of R releases. The first draft named "look forward to working", which stays under 5%
in both parties and is counted.

## Reproduce

`january/replay_df_minimum.py <Congress> <folder>` (needs `roster.json` in the folder, the raw archive and the
decrypted shards on H:), then `january/score_df_minimum.py <folder>`. The Independents check is
`january/restored_vs_top_line.py`.
