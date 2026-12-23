# The event alarm: results

Run on 2026-12-23, once, at the settings committed in `01ce908c` before any test day was read. The definition and the marks are in
`PREREGISTRATION.md` and `PREREGISTRATION-2.md`. No mark was moved. The figures on the public page come from `record.json`.

## Result

**It fails.** All eight marks had to hold and the first one does not: it caught 4 of 28 major outside events, and the mark was 67 percent. The other seven hold.

The test days are January 3, 2023 to December 21, 2026 in the live source: 47.6 months. The replay read 194,412 releases, from October 2020 on, because a day is also compared with
the same date in earlier years.

| Mark | Needed | Measured | 95% interval | Result |
|---|---|---|---|---|
| 1. Core events caught | at least 67% | 4 of 28, 14% | 6 to 31% | **failed** |
| 2. False alarms | at most 0.5 a month and 25% of alarms | 0.08 a month; 4 of 27, 15% | 6 to 33% | passed |
| 3. All alarms | at most 4 a month | 27, or 0.57 a month | | passed |
| 4. False alarms in quiet weeks | at most 0.5 in 30 days | 0 alarms in 172 days | | passed |
| 5. Fixed dates | at most 5% | 1 of 98, 1% | | passed |
| 6. Chance | at most 5% | 6 of 5,600, 0.1% | | passed |
| 7. Party labels swapped | identical | 1,449 of 1,449 days identical | | passed |
| 8. Missing and late days | no exceptions | 0 in 15 removed days | | passed |

For mark 2 the share's interval runs past the 25 percent mark: 27 alarms are too few to be sure of it.

## Why it misses events

Counted from the same releases, so this explains the result and does not replace it:

| Core events | Number | Alarm sounded | Held |
|---|---|---|---|
| Both parties turned to it | 6 | 4 | 2 |
| Only Democratic offices did | 2 | 0 | 0 |
| Only Republican offices did | 2 | 0 | 0 |
| Neither did | 18 | 0 | 0 |

It sounded on the removal of Speaker McCarthy, the October 2023 attack on Israel (the day after), the June 2025 war between Israel and Iran, and the February 2026
strikes on Iran. On the death of President Carter (December 29, 2024) and the strikes on Venezuela (January 3, 2026) the words passed and the alarm was held, because December 25, 2024 is in both comparisons
and had no releases. That day was Christmas. The rule treats a weekday with no releases as missing data, and on a holiday that is wrong. The rule stays as tested:
changing it now would be fitting it to the test. It is the first thing to fix in a next version, which would need days nobody has looked at.

Five days were held in all: December 11 and 29, 2024; November 18, 2025; January 3 and December 1, 2026. All five wait on Thanksgiving week or Christmas of 2024 or on Veterans Day week of that year. Held days
are not alarms and count in no figure above.

Taken over all 80 events in the register for these days, core or not, it caught 4.

## False alarms

Two readers who did not build it read all 27. They agreed on every one, so no third reader was needed.

| | Alarms | Event | Action | Yearly | Nothing |
|---|---|---|---|---|---|
| Live source, 2023 to 2026 | 27 | 3 | 20 | 3 | 1 |
| Other source, 2017 to 2020 | 45 | 7 | 38 | 0 | 0 |

The false ones are the 80th anniversary of D-Day, the first anniversary of the October 7 attack, the 25th anniversary of September 11, and one with nothing that fits the categories: a foreign leader's scheduled address to
Congress.

**Most alarms are Congress's own business.** 20 of 27 follow a vote, a ruling or an executive action. By the rule these are true alarms. An alarm more often means "both parties are answering the same
decision" than "something happened in the world".

The readers are AI models of one family, so their agreement is weaker evidence than two people agreeing would be. They matched most dates from search results and opened few pages.

## The other source, 2017 to 2020 (reported beside, no mark)

45 alarms in 47.9 months (0.94 a month). 7 of 25 core events caught (28 percent, interval 14 to 48). Both parties turned to 13 of the 25 and it caught 7 of those. Chance 0.3 percent. Fixed dates 0 of 87. 4
alarms in 182 quiet-week days, all of them read as real. Ends December 2020; its collection is not the live one, and docs/12 L1 bars adding the two together.

## Parties

The rule is one rule for both parties, and swapping the labels changes nothing on any of 1,449 days. An alarm needs both, so there is no separate count of alarms by party. What each party's silence costs is in the
table above: two core events were turned to by Democratic offices alone and two by Republican offices alone.

## Gaps and late releases

- Ten weekdays and five alarm days, drawn with the seed in `scripts/alarm/checks.py`, were each removed from the corpus. The removed day was never called quiet, and no later day sounded that had not
  sounded before. Seven later days were held.
- 93 of 1,035 test weekdays (9 percent), and most weekend days, were not measured: too few offices released anything, or nothing arrived.
- From April 15, 2026 the source recorded when each release was first collected. 70 percent had arrived 24 hours after their day ended and 79 percent after 72 hours. Judged on either, the same two alarms sound
  as with everything: September 11 and December 11, 2026. So on those 251 days an alarm would have been ready within a day.

## Compared with the screen already in the repository

`pipeline/surges.py` tests one party at a time. On the 496 tuning weekdays (2021 and 2022) with at least 5 offices a party, its gates pass on at least 177 days for one party or the other, and on 62 for both. That is
a floor: it was measured with a stricter correction than its own, and only on words common enough for the alarm. It is a daily ranking and not an alarm.

## What could not be tested

- **The real privacy list.** The replay used the test suite's stand-in list, because the real one can be read only inside GitHub Actions. The real list withholds more, so a word could drop out of an alarm.
- **Members who have left.** For days before 2026 the live source was collected in one pass in March 2026, mostly from members still serving. Days in 2021 to 2024 hold fewer offices than were in Congress.
- **Live arrival before April 15, 2026**, for the same reason.
- **The older phrase files.** They need the private salt and were not used.
- **The register.** It is drawn from outside lists and holds disasters, attacks, deaths and constitutional events. It holds few policy decisions, though most alarms are about those. Some dates rest on Wikipedia.

## Running it again

    python scripts/alarm/score.py DATA RAW scraped test
    python scripts/alarm/checks.py swap DATA scraped
    python scripts/alarm/checks.py gaps DATA scraped 0 8        # shares 0 to 7
    python scripts/alarm/checks.py arrival DATA 72
    python scripts/alarm/readers.py count DATA ONE TWO

`DATA` is the output of `scripts/alarm/extract.py` over `dwillis/congress-press` at `699a42aa5f6890b8344a182481d40bc4fd4ba447`. Without
the real privacy salt, put `python tests/replay_alarm.py` before the script's name (`extract`, `score`, `readers`, `checks`). Release text, words and readers' sheets are not in the repository.
