# 40 The event alarm

**State: built, switched off, and it failed one of its eight pass marks.** The measured record is `evaluation/alarm/RESULTS.md`. Release is Michael's.

## What it is

An alarm means that on this day many offices of both parties used the same words, and that the two parties taken together used those words at least twice as much as on any of the 28 days before. It describes the day it sounds on. It predicts
nothing (docs/10 tested prediction and retired it), names no cause and never says that anyone coordinated.

It counts offices from the statements themselves, one per joint release, so it needs neither the phrase ledger nor the older phrase files.

## Where it is

| File | What it does |
|---|---|
| `pipeline/alarm.py` | The rule. Pure: counts in, a verdict out. Settings are fixed; changing one needs a new test. |
| `pipeline/alarm_daily.py` | Runs the rule in RUN A on the product day and the three days before it, and decides what may be shown. |
| `pipeline/alarm_page.py` | The page of the measured record and the feed entries. |
| `pipeline/alarm-places.json` | Places that may be shown although releases capitalize them. |
| `evaluation/alarm/` | The marks, the past events and the results. |
| `scripts/alarm/` | The replay. |

## Two switches, both off

| Switch | What turning it on does |
|---|---|
| `EVENT_ALARM_NOTICE`, a repository variable | Michael gets one ntfy notice per alarm. The public manifest gains one unreadable code per judged day, for quiet days and alarms alike. Nothing else public changes. |
| `FEATURES["event_alarm"]`, a commit | Writes `data/derived/alarm/log.json`, adds `alarm.html` and its nav link, and adds one entry per alarm to `alerts/feed.xml`. |

With both off nothing is computed, written or printed. A reviewer built the whole site on `main` and on this branch: 2,741 files, byte for byte the same.

## The order for turning it on

Each step waits for its own yes from Michael.

1. **Private.** Set `EVENT_ALARM_NOTICE` to `true`. The first run can announce an alarm from the three days before.
2. **Page and feed.** docs/11 row 2.2 asks for 14 days with no false alarm first. The alarm sounds about every seven weeks, so 14 days would mostly test silence: also wait until it has sounded at least twice in private and he
   has read each one. Then turn on the feature, and in the same commit move `alarm` from `NON_INSTRUMENT_METHOD_MODULES` to `METHOD_VERSION_PROVIDERS`.
3. **Bluesky.** Not built. It would post only when an alarm sounds, behind `POSTING_ENABLED`, in the words of `alarm_daily.sentence`.

## Gaps, late releases and reruns

- A day with no releases, or too few, is `not_measured`. It is never quiet. A day no run judged is `not_judged`.
- If a day it compares with is missing, the alarm is `held`: logged, sent privately as held, and kept out of the feed.
- A day is judged only on releases first collected within three days of its end. A backfill can fill in comparison days and can never sound.
- A held alarm sounds if the missing day is filled in while its own day is still being judged, up to three days after it.
- The verdict comes from the statements each time. The manifest keeps a code, keyed with the privacy salt, of the verdict told for each day. A notice goes out when the code differs, so one that could not be delivered is sent
  again by the next run. A run whose alarm step fails, or that dies before its commit, can make the next run send the same notice twice.
- The Actions log is public. It says how many days were judged and never whether one sounded. A day that sounds takes longer to judge, up to about a minute, so the log's times could hint at a private alarm.

## What a reader sees

A name can be one word, and the hold on names catches capitalized names of two words or more. So a word is shown only when more than half the releases using it write it in lower case and never with a capital, or when it is
on the places list. A phrase is shown only when each of its words is. Any other word is counted and reported as withheld. A name that most releases write in lower case would still show. The page cites up to three releases a party for each alarm,
leaving out any whose address spells a word that could not be shown. The privacy list is applied again when the page and the feed are rendered. That hides some harmless words, such as an acronym or a senator's name, and that is the intended side to err on.

## Known faults

1. A holiday with no releases counts as a missing day, so Christmas can hold alarms for the 28 days after it and around the same date a year later. In the test it held Carter's death and the Venezuela strikes.
2. A day with one or two offices does not count as missing, so a hole in the source like November 13 to 29, 2024 can make a word look new.
3. "New" is judged on the two parties together, so one party's fresh use can carry a word the other has been using.
4. It is deaf to a subject already in heavy use. It was silent on the October 2025 shutdown.
5. It cannot hear one party alone, by design. Version 1 could, and sounded mostly for one party's bill days.
6. The daily run holds releases from January 1, 2025, and the test compared back to October 2020. `RESULTS.md` gives the figures both ways.

7. Some alarms cite fewer than three releases a party, because a release's address often spells a name. On December 11, 2026 it cites none for Democratic offices and one for Republican. docs/06 II asks for citations, so settle this
   before the page goes on.

Fixing 1 to 4 changes the rule. That is a version 3, tested on days after December 21, 2026 that nobody has looked at.

## What it depends on

Nothing in the open drafts. "Offices" here are counted from statements, so the count agrees with the ruling that "N of us" counts offices. If a draft changes `phrases._unit_key` or `joint_group`, joint releases group differently and
the replay should be run again.
