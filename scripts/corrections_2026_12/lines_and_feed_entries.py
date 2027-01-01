"""Writes entries 25 to 30 from docs/corrections-2026-12/lines-and-feed.json. Run from the repository root."""
import json,sys
from pathlib import Path
sys.path.insert(0,'.')
from pipeline import corrections
r=json.load(open('docs/corrections-2026-12/lines-and-feed.json',encoding='utf-8'))
B='https://www.onscript.news/'
def e(n,slug,sev,cat,days,day,orig,corr,how,cause,desc,res,status='resolved',corrected='2026-12-27'):
    row=dict(schema_version=3,correction_id='corr-2026-12-30-'+slug,severity=sev,category=cat,status=status,affected_days=days,
      logged='2026-12-30',day=day,detected_at='2026-12-25',acknowledged_at='2026-12-30',contained_at='2026-12-27',
      corrected_at=corrected,closed_at='2026-12-30' if status=='resolved' else None,original_url=B+orig,corrected_url=B+corr,
      detection_method=how,root_cause=cause,description=desc,resolution=res)
    corrections.validate([row])
    t=json.dumps(row,ensure_ascii=False,indent=1)
    assert '\u2014' not in t and '\u2013' not in t
    Path(f'docs/corrections-2026-12/entries/{n}-{slug}.json').write_text(t+'\n',encoding='utf-8')
    for d in days: assert Path(f'site/public/day/{d}.html').exists(),d
REC='Recounted on 2026-12-30 from every release then in our store.'
c=r['capitalized']; t=c['day_tables']; k=c['caps_only']; o=t['outcomes']
exact,partly=o['below, equals the count without capitalized-only sources'],o['below, capitalized uses explain part']
apostrophe=next(x for x in c['apostrophes']['pages'] if x['phrase']=="i'm proud to")
e(25,'capitalized-uses','major','mislabeled-measure',t['days'],t['days'][0],
 'phrases/ee7a588d1dd4fd9f.html','phrases/ee7a588d1dd4fd9f.html',
 'Review of 2026-12-25. '+REC+' Old phrase-page counts were read from the pages as they stood on the morning of 2026-12-27. Day tables were rechecked against only the releases we held when each table was made, so late releases and shared letters play no part.',
 'Two or more capitalized words in a row may be a private person\'s name, so since late July 2026 we have held them back from display. That hold also removed them from the counts.',
 f'Our phrase counts left out capitalized uses. "the farm bill" was printed with a peak of 9 independent sources in one day. With capitalized uses it is 40. "and national security" was printed with 17 and is 61. The error made the peak too low on {k["peak_rises"]} of the {c["pages_counted"]:,} phrase pages we were still updating, by {k["median_rise"]:g} sources in the middle case and {k["max_rise"]} at most. It made the count too low for at least one day on {k["some_day_raised_by_capitals"]} of them, and it made the first recorded date too late on {c["live_vs_printed"]["first_date_earlier"]}. Phrase tables on {len(t["days"])} day pages have the same error. We rechecked {t["rows_recounted"]:,} rows, and {t["rows_printed_lower"]} are too low because of it. In {exact} of those, capitalized uses are the whole difference. In the other {partly} they are part of it. The methodology page did not say that capitalized uses were left out.',
 f'Since 2026-12-27 the hold decides only which phrases may be shown. Once a phrase is shown, its capitalized uses count too, except a use that touches a name we withhold. Phrase pages we still update were rebuilt, with their first dates, and the methodology page states the rule. One gap remains. Phrase pages still treat the straight apostrophe and the curly one as different characters. "i\'m proud to" shows a peak of {apostrophe["live"]}, and it would be {apostrophe["either_apostrophe"]} with both spellings. {c["apostrophes"]["tracked_pages_with_higher_peak_if_read_as_one"]} of the {c["tracked_pages"]:,} pages we still update show a peak that is too low for this reason. A second change ran for the first time in the same job: near-identical letters now count as one source. That change lowers some counts. "the Epstein files" went from 48 to 66 with capitalized uses, and shows 63 after shared letters were joined. Published day records are not rewritten, so the tables on the listed days keep their low counts. Releases that arrive late can still move any count.')
n=r['nothing_else']; done=not n['filter_in_this_checkout_still_leaves']
MISSED=(f'A filter added on 2026-12-27 looks for such sentences before a line is published. It was incomplete. Run on the {n["lines_with_claim"]} lines, it leaves the claim standing in {n["lines_december_27_filter_leaves_claim_in"]}, and in {n["of_these_it_removes_nothing_from"]} of those it removes nothing. ')
WIDER=('On 2026-12-30 the filter was widened, and none of the sentences we found in those lines now gets through: the sentence is removed, or the line is replaced by the fixed template. ' if done else
       f'On 2026-12-30 the filter was widened, but it still leaves the claim in {n["lines_filter_in_this_checkout_still_leaves"]} of the lines, so this entry stays open. ')
e(26,'nothing-else-shared','major','unsupported-claim',n['days_with_page'],n['days'][0],
 'day/2026-12-23.html','methodology.html',
 'Review of 2026-12-25. On 2026-12-30 all 111 Daily Lines written by the language model through 2026-12-24 were read and compared with the phrase tables on the same pages.',
 'The language model was given the day\'s chosen claims and one phrase. It was not given the rest of the party\'s phrase table, so it could not know what else was shared.',
 f'{n["lines_with_claim"]} of the {n["model_lines"]} Daily Lines written by the language model through 2026-12-24 said that no message, or no other message, was shared, or shared widely. {n["by_party"]["D"]} were Democratic lines and {n["by_party"]["R"]} were Republican. The model had no basis for that. Each of them stood above a table listing at least one repeated phrase the line did not name. On 2026-12-23 the Republican line said "no other phrase or message was shared widely enough to report," while its table listed another phrase used by 8 offices.',
 MISSED+WIDER+'A wording we have not seen could still get through. Published lines are not rewritten, so the sentences remain on the listed days.',
 status='resolved' if done else 'open',corrected='2026-12-30' if done else None)
w=r['which_phrase']
q=w['no_phrase_sentence']; assert (q['lines'],q['false_above_own_table'],q['false_by_party'])==(24,17,{'R':17})
x=w['worded_another_way']; assert [(i['day'],i['party']) for i in x]==[('2026-09-14','D'),('2026-10-09','R')],x
N,W=w['lines_saying_synchronized_above_a_table'],w['by_party']
D27=sorted(set(w['days_wrong'])|set(q['false_days']))
e(27,'which-phrase-was-most-shared','major','contradicted-by-own-evidence',D27,D27[0],
 'day/2026-09-11.html','methodology.html',
 'Review of 2026-12-25. On 2026-12-30 each Daily Line through 2026-12-24 was compared with its party\'s own table on the same page, counting the offices in the releases we held when the record was made.',
 'The phrase came from a joint table that files a phrase used by both parties under one party only. It was also ranked by independent sources, while the line printed a number of offices.',
 f'{N} Daily Lines through 2026-12-24 used the word "synchronized" for a phrase and sat above a phrase table for the same party. In {sum(W.values())} of them, {W["D"]} Democratic and {W["R"]} Republican, that table listed another phrase that could have been named and that more offices used. On 2026-09-11 the Republican line named "ran toward danger," used by 8 offices, while its table listed "the 25th anniversary," used by 19. Two more lines made the same mistake in other words, one Democratic and one Republican. In {w["no_phrase_named_though_listed"]} more lines, {w["unnamed_by_party"]["R"]} Republican and {w["unnamed_by_party"]["D"]} Democratic, no phrase was named although the party\'s table listed one that could have been. 17 of those, all Republican, went further and said "No phrase was shared by 3 or more of us today." That was false. The table under each of them listed at least one phrase shared by 3 or more.',
 'Since 2026-12-27 the line and the post take the phrase from the party\'s own table and pick the one the most offices used, with two exceptions. A phrase that is mostly an official name that day is passed over. So is a phrase that is stock wording or is cut off mid-sentence. On 2026-12-28 the Democratic table shows "imminent threat to" with 21 offices, and the line names "an imminent threat" with 19. The four lines that have named a phrase since the change follow the rule. The "No phrase was shared" sentence can no longer be printed when the party\'s table lists a phrase. The listed days are those with a wrong pick or that false sentence. Their published lines are not rewritten.')
f=r['feed']; first=min(f['wrong'])
e(28,'feed-counts','minor','contradicted-by-own-evidence',[],first,'feed.xml','feed.xml',
 'Review of 2026-12-25. On 2026-12-30 every earlier version of the feed was read and each day\'s last entry was compared with the phrase tables on that day\'s page.',
 'The feed counted rows in a joint table that files each phrase under one party only. The day page lists each party\'s own phrases, at most 10 for each.',
 'The daily readings feed gave wrong phrase counts for 108 of the 119 days that had a phrase table. For 2026-12-23 it said 17 Democratic and 3 Republican phrases, and the page lists 10 and 10. The feed was too high for Democrats on 97 days and too low on 9. It was too low for Republicans on 91 days and too high on 10. The day pages themselves did not have this error.',
 'Since 2026-12-27 the feed counts the rows the page lists and says so. All 30 entries in the feed on 2026-12-30 match their pages. Copies already saved by feed readers may still show the old counts.')
s=r['shared_letters']; cut=s['claims_newly_under_3_by_cutoff']; pp=s['pages_falling_below_3_by_party_of_old_peak']; L=c['letters_after_caps']
e(29,'shared-letters','major','mislabeled-measure',s['days_newly_under_3'],s['days_newly_under_3'][0],'day/2026-08-18.html','methodology.html',
 'Review of 2026-12-25. '+REC+' Each release was grouped with and without the shared-letter rule.',
 'Offices often publish the same letter with a different introduction. Our test for copies compared whole releases, so a long introduction could make one letter look like several separate texts.',
 'We counted some copies of one letter as separate sources. A published claim needs at least three independent sources. Of 304 published claims through 2026-12-24, 26 had three or more under the old count and have fewer than three once copies are joined: 23 Democratic and 3 Republican. The offices did publish the words. What fails is our statement that they were independent sources. Of the 2,376 phrase pages we were still updating, 953 get a lower peak from this change, and 494 of those fall below three sources. '
 f'Of the 494, {pp["D"]} had their old peak among Democrats, {pp["R"]} among Republicans, and {pp["tie"]} were tied. {L["peak_rises"]} pages get a peak one higher, because an office with two releases that day can now count once in a shared letter and once on its own.',
 'Since 2026-12-27, releases from the same day count as one source when at least 60 percent of the eight-word runs in the shorter one also appear in the longer one. The 60 percent cutoff is our choice, and the result depends on it. When copies are joined only within each claim\'s own releases, '
 f'{cut["0.4"]["total"]} claims drop below three sources at 40 percent, {cut["0.6"]["total"]} at 60 and {cut["0.8"]["total"]} at 80. That is a narrower test than the one behind the 26 above. '
 'The change was merged that day and first ran early on 2026-12-28 UTC. The 494 pages, and 218 others that had already stopped being updated, keep their old numbers with a note and are left out of phrase search. This does not catch every copy. On 2026-08-18 one vaccine letter counted as five sources behind a published claim, and it still counts as three, because some copies share less than 60 percent of their wording with the rest. Published claims are not rewritten.')
m=r['completeness']
e(30,'complete-the-next-morning','major','mislabeled-measure',[],'2026-07-11','index.html','index.html',
 'Review of 2026-12-25. On 2026-12-30 the number of releases behind each published reading was compared with the number we now hold for the same party and day.',
 'We assumed that offices post their releases by the next morning. Many post later, or reach our source later.',
 f'The home page said press releases for a given day "are complete the next morning." They were not. From 2026-07-11 to 2026-12-24 our readings used {m["published_on"]:,} releases. On 2026-12-30 we held {m["held_now"]:,} for the same days. Counting each party\'s day separately, 302 of 334 grew after the reading, and 25 readings used fewer than half of the releases we now hold. For 2026-12-10 the Democratic reading used 71 releases and we now hold 171. The Republican reading used 37 and we now hold 87.',
 f'On 2026-12-27 the sentence was replaced with one saying that a reading covers the releases we held "the next morning," and that some offices post late. The time in that wording was itself often wrong. Of {sum(m["reading_made"].values())} readings from 2026-07-11 to 2026-12-29, {m["reading_made"]["after noon the next day or later"]} were made after noon the next day, Washington time, or later. On 2026-12-30 it was changed again. It now says: "This reading covers the releases we held when it was made. Some offices post late, so later counts for the same day can be higher." Published readings are not rewritten, so their counts stay as they were when each reading was made.',
 corrected='2026-12-30')
