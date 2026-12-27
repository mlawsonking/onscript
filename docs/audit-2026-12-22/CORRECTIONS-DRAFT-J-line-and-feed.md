# DRAFT corrections entries (Daily Line, feed, shared letters, completeness, 2026-12-26). NOT PUBLISHED.

Nothing reads this file. Publishing any of these is Michael's decision. Each can be its own entry.

## 1. "Nothing else was shared" (finding 9)

82 of the 111 Daily Lines written by the model carry a sentence such as "no message was shared widely enough to
call dominant". The model was never given the rest of the table, so it could not know. All 82 sit above a table
that lists repeated phrases. On 2026-12-23 the Republican line said no other phrase was shared widely while its
table listed one at 8 offices. Resolution: those sentences are removed before a line is published.

## 2. "Our most synchronized phrase" (finding 9)

The phrase was taken from a table that files a phrase both parties share under the larger caucus only, and it was
ranked by independent sources while the line printed offices. Replaying 178 days, 53 of 221 lines named a
phrase when the party's own list held one that more offices used, and on 32 more party-days no phrase was named though
the list held one. On 2026-09-11 the Republican line named "ran toward danger" (8
offices); "the 25th anniversary" was in 20. Resolution: the line, the post and the page's table use one list.

## 3. Feed counts (finding 14)

On 108 of 119 days with a phrase table the feed's counts did not match the page. For 2026-12-23 it said 17
Democratic and 3 Republican phrases; the page lists 10 and 10. Resolution: the feed counts the listed rows.

## 4. Claims below the three-office rule (finding 13)

2026-10-15 D ("we write to express") and 2026-11-20 D ("in the House of Representatives") say "3 of us" and rest on 2
offices. 2026-07-27 D has a third such claim, in a line that was withheld. Seven claims on 2026-06-30 and
2026-07-11 have no stored link. Resolution: the note beside each claim says so. Prose is not rewritten.

## 5. One shared letter counted as several sources (finding 6; fixed in the shared-letter pull request)

On 2026-08-18 six Democratic offices reissued one vaccine letter, and we counted them as separate sources. How
often this happens depends on how much shared wording makes two releases one letter. Of 304 stored claims, 39
rest on fewer than three distinct texts when 40% of eight-word runs are shared, 28 at 60%, and 7 at 80%. The
offices did each publish the words; the claim that they are independent is what fails.

Michael chose 60% on 2026-12-27. Resolution: releases of one day are one source when at least 60% of the shorter
one's eight-word runs are in the longer one (`document_families.shared_letters`, `config.SHARED_LETTER_SHARE_MIN`).
Replayed on 21,444 releases since June 25: 386 letters are joined, 708 releases change source, and 15,794
day-by-day source units become 15,621. Of the 304 stored claims, 29 now rest on fewer than three sources (3 did
before): 23 of the 26 new ones are Democratic, 3 Republican. The 28 above was measured inside each claim; the
rule reads the whole day, and the two agree on 27. Stored claims are not rewritten. Of 2,370 phrase pages in
the replayed ledger, 896 get a lower peak, 520 of them below three sources (466 Democratic, 54 Republican). Those
520, and about 220 that had already left the ledger, keep their numbers, carry a note and leave phrase search. 9
pages gain one, because an office's own release now counts beside the letter it joined. **What it does not fix:** the
2026-08-18 letter goes from five sources to three, not one, because three of its six copies share only 48% to 58%
with the rest. At 50% it would be one. **Publish only after the pull request has merged and run once.**

## 6. "Complete the next morning" (finding 7; fixed in the shared-letter pull request)

The home page says press releases for a day are complete the next morning. Over 306 party-days since July 10 we
published on 13,427 releases and now hold 16,574. 274 of the 306 grew, and 25 were published with under half. For
2026-12-10, Democrats, 71 became 171. Approved by Michael on 2026-12-27; the page says it once the pull request merges: "This reading covers the releases we held the next
morning. Some offices post late, so later counts for the same day can be higher."
