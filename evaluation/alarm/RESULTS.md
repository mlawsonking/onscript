# The event alarm: results

Run on 2026-12-23, once, at the settings committed in `01ce908c` before any test day was read. The definition and the marks are in
`PREREGISTRATION.md` and `PREREGISTRATION-2.md`. No mark was moved. The figures on the public page come from `record.json`.

## Result

**It fails.** All eight marks had to hold and the first one does not: it caught 4 of 28 major events, and the mark was 67 percent. The other seven hold.

The test days are January 3, 2023 to December 21, 2026 in the live source: 47.6 months. The replay read 194,412 releases, from October 2020 on, because a day is also compared with
the same date in earlier years.

| Mark | Needed | Measured | 95% interval | Result |
|---|---|---|---|---|
| 1. Core events caught | at least 67% | 4 of 28, 14% | 6 to 31% | **failed** |
| 2. False alarms | at most 0.5 a month and 25% of alarms | 0.08 a month; 4 of 27, 15% | 0.02 to 0.22 a month; 6 to 33% | passed |
| 3. All alarms | at most 4 a month | 27, or 0.57 a month | 0.37 to 0.83 | passed |
| 4. False alarms in quiet weeks | at most 0.5 in 30 days | 0 in 172 days | 0 to 0.64 in 30 days | passed |
| 5. Fixed dates | at most 5% | 1 of 98, 1% | 0.2 to 5.6% | passed |
| 6. Chance | at most 5% | 6 of 5,600, 0.1% | 0 to 0.2% | passed |
| 7. Party labels swapped | identical | 1,449 of 1,449 days identical | | passed |
| 8. Missing and late days | no exceptions | 0 in 15 removed days; late rule by unit test only | | passed |

Shares carry Wilson intervals, and monthly rates exact Poisson ones. **On marks 2, 4 and 5 the interval runs past the mark**, so the test is too short to be sure of those three. For the late half of mark 8 there are only
made-up releases in `tests/test_event_alarm.py`.

## Why it misses events

Counted from the same releases, so this explains the result and does not replace it. The share is the most offices that named any of the event's register terms on one of its four days, over the
larger of the usual number and the number that released that day.

| Core events | Number | Sounded | Held | Silent |
|---|---|---|---|---|
| At least a quarter of both parties' offices named it | 11 | 4 | 2 | 5 |
| A quarter of one party's only | 2 | 0 | 0 | 2 |
| Neither | 15 | 0 | 0 | 15 |

It sounded on the removal of Speaker McCarthy, the October 2023 attack on Israel (the day after), the June 2025 war between Israel and Iran, and the February 2026 strikes on Iran.

**Silent though both parties named it, five:** the strikes on Iran's nuclear sites in June 2025, the October 2025 shutdown and the January 2026 shutdown, because their words were already in heavy use in at least one party and this rule hears only words that are new; and the
May 2024 verdict and the July 2024 shooting of Mr. Trump, because fewer than three new words passed in both parties at once. A shutdown everyone is arguing about in advance is outside what it can hear.

**Held:** the death of President Carter (December 29, 2024) and the strikes on Venezuela (January 3, 2026). The words passed. Both days are compared with December 25, 2024, which had no releases. That was Christmas. The rule treats a weekday
with nothing as missing data, and on a holiday that is wrong.

**The 15:** for some, few offices wrote anything. For others the day was a weekend and could not be measured: three or four of the four days were too thin for the January 2024 storm, the 2025 Texas floods, the Nigeria strikes and the February 2026 lapse. For those the
releases cannot say whether offices turned to the event.

The preregistration also promised a stricter count: one term reaching a quarter of offices and twice its 28-day high. In both parties 6 (4 sounded, 2 held), Democratic offices only 2, Republican only 2, neither 18. That is nearly the
alarm's own test, so 4 of those 6 (interval 30 to 90 percent) says little about how good the alarm is.

Over all 80 events in the register for these days, core or not, it caught 4.

Five days were held in all: December 11 and 29, 2024; November 18, 2025; January 3 and December 1, 2026. Two wait on Christmas 2024. Three wait on a hole in the source: from November 13 to 29, 2024 every weekday has 0 to 2 offices a party, against 35 to 40 before.
Only days with no release at all count as missing, so the days in that hole with one or two offices are compared with as if they were real. That makes a word look newer than it may be. Held days count in no figure above.

## False alarms

Two readers who did not build it read all 27. They agreed on every one, so no third reader was needed.

| | Alarms | Event | Action | Yearly | Nothing |
|---|---|---|---|---|---|
| Live source, 2023 to 2026 | 27 | 3 | 20 | 3 | 1 |
| Other source, 2017 to 2020 | 45 | 7 | 38 | 0 | 0 |

The false ones are the 80th anniversary of D-Day, the first anniversary of the October 7 attack, the 25th anniversary of September 11, and one that fits no category: a foreign leader's scheduled address to
Congress. The first two dates are not among the 98 fixed dates of mark 5, so mark 5 understates how often an anniversary sounds.

**Most alarms are Congress's own business.** 20 of 27 follow a vote, a ruling or an executive action. By the rule these are true alarms. An alarm more often means "both parties are answering the same
decision" than "something happened in the world".

The readers are AI models of one family, not people. They cited the same page for 18 of the 27, matched most dates from search results and opened few pages, so their agreement is weak evidence. A later reviewer thought February 6, 2024 doubtful:
the two parties were mostly on different bills. Counting it false gives 5 of 27, 19 percent, which still passes.

## The other source, 2017 to 2020 (reported beside, no mark)

45 alarms in 47.9 months (0.94 a month). 7 of 25 core events caught (28 percent, interval 14 to 48). By the stricter count both parties turned to 13 of the 25. It caught 7 of those and **missed 6 with no day held**: the dismissal of the FBI director, the removal of Attorney General Sessions, the
Pittsburgh and El Paso shootings, the coronavirus emergency and the death of Justice Ginsburg. So the rule itself misses events both parties turn to. Chance 0.3 percent. Fixed dates 0 of 87. 4 alarms in 182 quiet-week days, all read as real. It ends in December 2020, its
collection is not the live one, and docs/12 L1 bars adding the two together.

## The daily run is not quite what was tested

The replay compares a day with the same dates back to October 2020. The daily run holds releases from January 1, 2025 only. Run over the same months with only the years the daily run would hold (the year before and the
current one), the same rule gives **32 alarms (0.67 a month) and 5 of 28 core events**, with 5 days held. The fifth event is Venezuela. Four other days also sound that did not in the test: January 3, 2023, March 6 and 13, 2024, and December 1, 2026. Nobody has read those for false alarms. This was
measured after the test and carries no mark. In 2026 it is 6 alarms.

`scripts/alarm/checks.py daily` runs the daily code itself on normalized 2026 releases against the replay at that depth: the same verdict and the same words on 21 of 21 days, the six alarms and 15 drawn from the others.

## Parties

The rule is one rule for both parties, and swapping the labels changes nothing on any of 1,449 days. An alarm needs both, so there is no separate count of alarms by party. Two events were named by a quarter of only one party's offices: the March 2023
indictment of Mr. Trump (Republican 27 percent, Democratic 22) and the dismissal of Attorney General Bondi (Democratic 35 percent, Republican 5).

**"New" is judged on the two parties together.** Each party must reach a fifth of its offices, but a word can pass because one party took it up while the other had been using it. On 8 of the 27 alarm days fewer than three words were new in each party by
itself. The preregistration's one-sentence definition ("in both parties at once, far more offices than usual") promises more than the rule does; the page and the notice use a corrected one.

## Gaps and late releases

- Ten weekdays and five alarm days, drawn with the seed in `scripts/alarm/checks.py`, were each removed from the corpus. The removed day was never called quiet, and no later day sounded that had not
  sounded before. Six more days were held, five of them alarms in the test, October 7, 2023 among them. One lost day can silence a real alarm for a month, which is the price of not guessing.
- 93 of 1,035 test weekdays (9 percent), and most weekend days, were not measured: too few offices released anything, or nothing arrived.
- From April 15, 2026 the source recorded when each release was first collected. 70 percent had arrived 24 hours after their day ended and 79 percent after 72 hours. Judged on either, the same two alarms sound
  as with everything: September 11 and December 11, 2026.

## Compared with the screen already in the repository

`pipeline/surges.py` tests one party at a time. On the 496 tuning weekdays (2021 and 2022) with at least 5 offices a party, its gates pass on at least 177 days for one party or the other, and on 62 for both. That is
a floor: it was measured with a stricter correction than its own, and only on words common enough for the alarm. It is a daily ranking and not an alarm.

## What could not be tested

- **The real privacy list.** The replay used the test suite's stand-in list, because the real one can be read only inside GitHub Actions. The real list withholds more, so a word could drop out of an alarm.
- **Members who have left.** For days before 2026 the live source was collected in one pass in March 2026, mostly from members still serving. Days in 2021 to 2024 hold fewer offices than were in Congress.
- **Live arrival before April 15, 2026**, for the same reason.
- **The older phrase files.** They need the private salt and were not used.
- **The register.** It is drawn from outside lists and holds disasters, attacks, deaths and constitutional events. It holds few policy decisions, though most alarms are about those. Some dates rest on Wikipedia. Two of its search terms
  are surnames known from public court cases.
- **That the test was run once.** The commits show the settings were fixed first. They cannot show that nobody looked.

## Running it again

    python scripts/alarm/score.py DATA RAW scraped test
    python scripts/alarm/checks.py swap DATA scraped
    python scripts/alarm/checks.py gaps DATA scraped 0 8        # shares 0 to 7
    python scripts/alarm/checks.py arrival DATA 72
    python scripts/alarm/checks.py depth DATA 2023 2024 2025 2026
    python scripts/alarm/checks.py reach DATA RAW scraped
    python scripts/alarm/checks.py daily DATA RAW
    python scripts/alarm/readers.py count DATA ONE TWO

`DATA` is the output of `scripts/alarm/extract.py` over `dwillis/congress-press` at `699a42aa5f6890b8344a182481d40bc4fd4ba447`. Without
the real privacy salt, put `python tests/replay_alarm.py` before the script's name (`extract`, `score`, `readers`, `checks`). Release text, words and readers' sheets are not in the repository.
