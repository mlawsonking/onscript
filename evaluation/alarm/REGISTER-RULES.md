# How the past events were chosen

The alarm is tested against events recorded by others. Nothing here comes from OnScript's output, and
these rules were written before any replay result was read.

## The lists

An event enters the register if it is on at least one of these, for January 2013 to December 21, 2026:

1. **AP.** The Associated Press year-end poll of editors on the top stories of the year, for every year it was taken.
2. **Google.** Google's Year in Search, United States, the "News" (or "News events") list.
3. **Flags.** A presidential proclamation ordering flags to half-staff, except the ones made every year for a fixed date.
4. **Constitutional shocks**, listed in full whether or not another list has them: the start of a lapse in federal
   appropriations that closed agencies for at least one weekday; a House vote to impeach a president; the removal or
   resignation of a Speaker of the House; the removal, resignation or death in office of a president or vice
   president; the first criminal indictment, and each criminal verdict, of a sitting or former president.
5. **Yearly pages.** Every event on Wikipedia's "YYYY in the United States" page, or its page for the wider year, that meets test A, B, D or F
   below. This list was added after the first four were collected, and before any replay result was read, because
   they turned out thin for 2024 to 2026: polls had stopped, and few flag orders were made.

## What is left out

- Anything with no single first day (an investigation, a trend, a season, a movement).
- Sport, entertainment, products, lotteries, weather curiosities, astronomy, and deaths of people who held no public office,
  unless list 3 has them.
- Anything whose date was public 30 days or more beforehand: elections, inaugurations, State of the Union addresses,
  planned summits. Those go to the scheduled list, which tests for false alarms.

Every entry left out is kept in the file with the reason.

## The date

The first calendar day, United States Eastern time, on which the event happened or was announced. For a storm, the day of its deadliest United
States landfall. For a death, the day it was announced.

## Large events

An event is **large** if one of these is true. The pass mark uses a subset of these, described under Core events.

- A. An attack or accident in the United States that killed 10 or more people, or an attack on the Capitol, a president,
  a candidate for president, or a member of Congress.
- B. The start of a war, an attack abroad that killed 100 or more people, 10 or more United States service members
  killed in one action, or the first United States strike on a country in a new conflict.
- C. A decision of the Supreme Court.
- D. A constitutional shock from list 4, the death of a sitting justice or a former president, or a president's
  dismissal of an FBI director or attorney general.
- E. A lapse in appropriations from list 4.
- F. A natural disaster that killed 50 or more people in the United States, or the declaration of a national
  emergency over a disease.

## Core events

Test A to F, read strictly, also admits events that no reasonable reader would expect to move both parties' press offices, such as a
fatal bus crash or a massacre in a country the United States is not party to. So the pass mark rests on **core** events, a narrower set fixed by
these rules before any replay result was read:

- An attack in the United States that killed 10 or more people, not counting the attacker; an accident that killed 50 or more.
- An attack in which someone was hurt on the Capitol, on a president, on a candidate for president, or on members of Congress gathered as such.
- The first United States strike on a country in a new conflict, or the start of a war the United States fights in; the start of a war in, or an attack that
  killed 100 or more in, Israel, Ukraine or a NATO country; 10 or more United States service members killed in one attack.
- Everything under C, D and E, except the dismissal of an acting attorney general.
- Everything under F.

Every other kept event is reported beside the core events, without a pass mark.

## Match terms

Each event carries 3 to 12 lower-case terms, written before any replay output was seen: the place, the law or institution, and the
plain words for what happened. An alarm catches the event if it sounds for a day from the event's date to three days after,
and one of its phrases contains one of the terms.

## Names

No entry names a private person. An event usually known by a private person's name is described by its place and date.
