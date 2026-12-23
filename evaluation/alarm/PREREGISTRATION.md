# The event alarm: definition, test and pass marks

Written and committed on 2026-12-23, before any replay result was read. Nothing below the line "Fixed" may change after
that. A later change is a new version with its own test on days this version never used.

What had been looked at before writing: the number of releases and offices per day in the source, the repository's
documents (including docs/10, which names a few of the largest phrase days of 2017 to 2026), and general
knowledge of the news. No alarm, phrase count or catch had been computed.

## Fixed

### What an alarm means

On this day, far more offices of one party than usual released statements using the same new words.

It is a measurement of press releases. It does not say why, it does not say that anyone coordinated, and it does not predict
anything. docs/10 already tested prediction and retired it: shared phrases are born at full size, so there is no early sign to see. This
alarm sounds on the day itself.

### What is counted

- Lane 1 press releases only, one source at a time (docs/12 Law L1), Democrats and Republicans separately, with the same rules and numbers.
- Phrases of three to six words from the production tokenizer, with its filters for boilerplate and for people's names. A
  phrase the live instrument withholds is not counted.
- **Uses** of a phrase on a day are distinct source units: a joint release counts once however many offices signed it, so one letter with 40
  signatures cannot sound the alarm. What a reader is shown is the number of distinct **offices**, as Michael ruled on 2026-12-22.
- **Usual offices** for a party: the median number of offices that released anything on a weekday, over the last 20 weekdays that have data.
- **Strength** of a phrase on a day: uses divided by the larger of usual offices and the offices that released that day.

### The rule

A phrase qualifies for a party on a day when all of these hold:

1. Strength is at least T.
2. Uses are at least K.
3. Strength is at least R times the phrase's highest strength on any of the 28 days before.
4. Strength is at least R times the phrase's highest strength within 10 days of the same date in any earlier year the source covers. This is
   what keeps yearly dates quiet. It cannot work in a source's first year.

An alarm sounds on a day when at least one phrase qualifies and is not a continuation. A phrase is a continuation when half or more of the units using
it that day also use a phrase from an alarm of the 14 days before. One day is at most one alarm, whichever party or subject.

T, R and K are the only settings. They are chosen from T in {0.10, 0.125, 0.15, 0.175, 0.20, 0.25, 0.30, 0.35, 0.40}, R in {2, 3, 4, 5}
and K in {6, 8, 10}, on the tuning days alone: the set that catches the most core events with at most 2.5 alarms a month, ties going to fewer alarms, then
to the larger T, R and K in that order. The existing screen in `pipeline/surges.py` is measured on the same days for comparison.

### Days

| Source | Tuning | Final test |
|---|---|---|
| Office scraper (the live source) | 2021-01-03 to 2022-12-31 | 2023-01-03 to 2026-12-21 |
| ProPublica import (ended 2021-01-03) | 2013-07-01 to 2016-12-31 | 2017-01-03 to 2020-12-31 |

The live source decides pass or fail. The ProPublica result is reported beside it against the same marks. The final test is run once.

### Past events

`REGISTER-RULES.md` says how they were chosen and `register.json` holds them with their match terms. A catch is an alarm on the event's day or one
of the three days after, with a qualifying phrase that contains one of the event's terms as whole words.

### False alarms

Every alarm in the live source's test days, and 60 drawn at random from the other source's (seed 20261223), goes to two readers who did not build the alarm. Each sees
the date, the parties, the phrases and the headlines of some of the releases, may search the web, and picks one:

- **event**: something unscheduled happened that day or in the three days before, and the phrases are about it;
- **action**: a vote in either chamber, a law signed or vetoed, an executive or agency decision, a court ruling, a nomination, or an announcement by a
  president or party leader, in the same days, and the phrases are about it;
- **yearly**: a holiday, anniversary, awareness day or yearly event;
- **nothing**: none of these can be found, or the phrases are stock wording, or it is one letter or bill introduction.

The first two need a source dated within those days. A third reader settles a split. **Yearly** and **nothing** are false alarms. The readers are AI models, not people, and
the report says so.

### Pass marks, on the live source's test days

1. Core events caught: at least 67 percent.
2. False alarms: at most 0.5 a month, and at most 25 percent of all alarms.
3. All alarms: at most 4 a month.
4. Quiet weeks (August 1 to 31, and December 20 to January 3): at most 0.5 false alarms per 30 days.
5. Fixed dates in `register.json`: an alarm on the date's own subject on at most 5 percent of them.
6. Chance: the same events moved to random other days of the same year are "caught" at most 5 percent of the time.
7. Swapping the party labels gives exactly the swapped alarms.
8. Missing data: a day with its releases removed is never reported as quiet, and the days after it raise no alarm they
   would not have raised anyway. Releases that arrive more than three days late never sound an alarm. No exceptions.

All eight must hold for a pass. Catches and false alarms are also given per party. Every rate comes with its count and a 95 percent interval (Wilson).
