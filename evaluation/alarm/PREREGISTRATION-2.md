# The event alarm, version 2: what changed, before its test

Written and committed on 2026-12-23 after version 1 was tried on tuning days and rejected, and before anything was measured on a
test day. `PREREGISTRATION.md` still holds except where this page says otherwise. The past events, the days, the reading of false alarms and
all eight pass marks are unchanged.

## Why version 1 was rejected

On the live source's tuning days (2021 and 2022) the best setting caught 6 of 18 core events at 3 or more alarms a month, and about five in six alarms were one
party's releases on the day of its own bill. The final settings would not have met the marks. No test day was looked at.

The tuning days also showed a limit no method can pass. For about 11 of the 18 core events, few offices of either party wrote anything about the event within
three days. One office's releases named the Surfside building collapse. **So the first pass mark, 67 percent of core events, will probably
not be met.** It stays, and the result will be reported against it.

## The new definition

**On this day, in both parties at once, far more offices than usual used the same new words.**

- Single words and two-word phrases are counted in place of three to six words, with the production tokenizer, sentence bounds, boilerplate list and hold on people's
  names. Words that only say when a release was written, or that it is a release, are left out (`CALENDAR_WORDS`).
- Strength is computed for each party as before. **Both** is the mean of the two parties' strengths, and **weaker** is the smaller one.
- A word is **new** when all of these hold: both is at least 0.25; weaker is at least 0.20; at least 3 source units in each party use it; both is at least 2
  times its highest on any of the 28 days before; and at least 2 times its highest within 10 days of the same date in any earlier year covered.
- An alarm sounds on a day with **3 or more** new words, unless it continues an alarm of the 14 days before: half or more of the releases using the new words also use a
  word from that alarm, and the loudest new word is not 1.25 times as loud as that alarm's loudest.
- Words that pass the same two strength levels and reach 2 times their 28-day average, without being new, are listed with the alarm as **loud**. A catch may rest on a
  new or a loud word.

The four numbers were chosen by judgment from 420 settings on the tuning days of both sources together. At these settings the tuning days give 61 alarms in 66
months and catch 6 of 33 core events. The setting that caught the most core events (9 of 33)
sounded about 1.7 times a month and often on a single word. This one sounds about once a month there, and needs three words so that a reader can tell what it is about.

## Gaps

- **Missing**: no release from either party on a day that should have had some. **Incomplete**: under 40 percent of the offices expected for that weekday. **Thin**: fewer than 5
  offices expected. None of these is ever called quiet.
- When any comparison day is missing, a day that would sound is **held**: recorded, with the missing day named, and not sounded.
- Under 10 weekdays with data in the last 28 days, nothing is judged.

## Also reported, without a mark

- How many core events both parties turned to: one of the event's terms was used on one of the four days by at least 25 percent of each party's offices (over
  the same denominator as strength), and that was at least twice that term's highest of the 28 days before in that party. The catch rate is given for those
  events too. This comes from the same releases, so it explains the main result and does not replace it.
- Core events only one party turned to, by party. Version 2 cannot hear them.
- For April 15 to December 21, 2026, when the source recorded each release's first collection every day: which alarms would have sounded with only the releases
  collected by then, and how long after the day.
