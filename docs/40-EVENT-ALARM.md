# 40 The event alarm

**State: built, switched off, and it failed one of its eight pass marks.** The measured record is `evaluation/alarm/RESULTS.md`. Release is Michael's.

## What it is

An alarm means that on this day, in both parties at once, far more offices than usual used the same new words. It describes the day it sounds on. It predicts
nothing (docs/10 tested prediction and retired it), names no cause and never says that anyone coordinated.

It counts offices from the statements themselves, one per joint release, so it needs neither the phrase ledger nor the older phrase files.

## Where it is

| File | What it does |
|---|---|
| `pipeline/alarm.py` | The rule. Pure: counts in, a verdict out. Settings are fixed; changing one needs a new test. |
| `pipeline/alarm_daily.py` | Runs the rule in RUN A on the product day and the three days before it. |
| `pipeline/alarm_page.py` | The page of the measured record and the feed entries. |
| `pipeline/alarm-places.json` | Places that may be shown although releases capitalize them. |
| `evaluation/alarm/` | The marks, the past events and the results. |
| `scripts/alarm/` | The replay. |

## Two switches, both off

| Switch | What turning it on does |
|---|---|
| `EVENT_ALARM_NOTICE`, a repository variable | Michael gets one ntfy notice per alarm. Nothing public changes. |
| `FEATURES["event_alarm"]`, a commit | Writes `data/derived/alarm/log.json`, adds `alarm.html` and its nav link, and adds one entry per alarm to `alerts/feed.xml`. |

With both off nothing is computed, written or printed, and the site is byte for byte what it was.

## The order for turning it on

Each step waits for its own yes from Michael.

1. **Private.** Set `EVENT_ALARM_NOTICE` to `true`. docs/11 row 2.2 asks an alert feed for 14 days with no false positive first. At about one alarm every seven weeks, 14 days would mostly test silence, so leave it
   private until it has sounded at least twice and he has read each one.
2. **Page and feed.** Turn on the feature, and in the same commit move `alarm` from `NON_INSTRUMENT_METHOD_MODULES` to `METHOD_VERSION_PROVIDERS`.
3. **Bluesky.** Not built. It would post only when an alarm sounds, behind `POSTING_ENABLED`, in the words of `alarm_daily.sentence`.

## Gaps, late releases and reruns

- A day with no releases, or too few, is `not_measured`. It is never quiet. A day no run judged is `not_judged`.
- If a day it compares with is missing, the alarm is `held`: logged, sent privately as held, and kept out of the feed.
- A day is judged only on releases first collected within three days of its end. A backfill can fill in comparison days and can never sound.
- The verdict comes from the statements each time and nothing is remembered between runs. A notice goes out when the last collect, on what it had seen, would not have reached the same verdict.
- If the notice cannot be delivered, the run says only that. The Actions log is public, so it never prints an alarm's words.

## What a reader sees

A surname can be one word, and the hold on names catches capitalized names of two words or more. So a word is shown only when at least half the releases using it write it in lower case, or it is on the
places list. Any other word is counted and reported as withheld. That hides some harmless words, such as an acronym or a senator's name, and that is the intended side to err on.

## Known faults

1. Christmas and Thanksgiving with no releases count as missing days, so they hold alarms for 28 days and again a year later. It cost two of the six events both parties turned to. The fix is a list of
   federal holidays, as version 3, tested on days after December 21, 2026.
2. It cannot hear one party alone, by design. Version 1 could and sounded mostly for one party's bill days.

## What it depends on

Nothing in the open drafts. "Offices" here are counted from statements, so the count agrees with the ruling that "N of us" counts offices. If a draft changes `phrases._unit_key` or `joint_group`, joint releases group differently and
the replay should be run again.
