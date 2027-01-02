"""Words beside votes: the number rule, the official tally check, whose release it is, and that off means off."""
from __future__ import annotations

import contextlib
import io
import json
import re
import tempfile
from collections import defaultdict
from pathlib import Path

import _suite
from pipeline import (attribution, bill_mentions, bill_versions, build, config, denominators, document_families, roll_calls, site,
                      votes_page, words_votes)

ROSTER = denominators.load_roster()
INDEX = attribution.build_index(ROSTER)
DAY = "2026-03-10"
BILLS = {b: "" for b in ("hr1", "hr2", "hr5", "hr22", "hr1234", "hr5376", "hr7301", "s1", "s5", "s18", "s1234",
                         "hjres31", "hjres42", "hjres140", "sjres7", "sjres84")}


def named(text, *, title="", day=DAY, bills=BILLS):
    return bill_mentions.named_bills(title, text, day, bills)[0]


# --- the number rule ----------------------------------------------------------------------------------

def test_every_ordinary_spelling_of_a_number_is_read():
    for text, bill in (
            ("Today I voted on H.R. 1234.", "hr1234"), ("H.R.1234, the Example Act", "hr1234"), ("HR 1234", "hr1234"),
            ("HR. 1234", "hr1234"), ("H. R. 1234", "hr1234"), ("H.R 1234 passed", "hr1234"), ("H.R. No. 1234", "hr1234"),
            ("H.R.\u00a01234", "hr1234"), ("the Example Act (H.R. 1234)", "hr1234"), ("H.R. 1234/S. 5", "s5"),
            ("voted for S. 5", "s5"), ("S.5, the Laken Riley Act", "s5"), ("H.J.Res. 31", "hjres31"),
            ("H.J. Res. 31", "hjres31"), ("H. J. Res. 31", "hjres31"), ("HJ Res 31", "hjres31"), ("H.J. RES. 31", "hjres31"),
            ("House Joint Resolution 31", "hjres31"), ("S.J.Res. 7", "sjres7"), ("SJ Res 7", "sjres7"),
            ("Senate Joint Resolution 7", "sjres7")):
        assert bill in named(text), text
    assert named("", title="Statement on H.R. 1") == {"hr1"}


def test_a_list_of_bills_gives_each_of_them():
    text = "Votes this week:\n\u2022 H.R. 1 (No)\n\u2022 H.R. 22 (Yes)\n\u2022 S. 5 (Yes)\n\u2022 H.J.Res. 140 (No)"
    assert named(text) == {"hr1", "hr22", "s5", "hjres140"}
    assert bill_mentions.count_numbers("H.R. 1", text) == 4


def test_numbers_that_are_not_these_bills_are_not_read():
    for text in ("The U.S. 5 highway", "along U. S. 5 near", "Section 5", "page 22", "$5 billion", "H.Res. 5", "H. Res. 5",
                 "HRes 5", "S.Res. 5", "S. Res. 5", "S.Con.Res. 7", "H.Con.Res. 14", "S.Amdt. 5", "S. 5th Street", "102 S. 5 Main",
                 "1200 S. 18 Street", "S. 5,000", "S. 5.2", "S. 5%", "S. 5 million", "S-5 Capitol", "SH-1", "Room S 1",
                 "202-225-1234", "HB 1234", "SB 5", "House Bill 1", "Senate Bill 5", "H.R. 12345", "H.R. 12", "CHR 1",
                 "A6313/S5", "S. Rept. 5", "H. Rept. 22", "Harry S. Truman", "J.S. 5", "R.S. 5", "347 U.S. 483", "GS-5"):
        assert not named(text), text


def test_a_house_bill_and_its_companion_stay_apart():
    assert named("H.R. 1234, companion to a Senate bill") == {"hr1234"}
    assert named("The Senate companion is S. 1234.") == {"s1234"}
    assert named("H.J.Res. 42") == {"hjres42"} and named("S.J.Res. 7") == {"sjres7"}


def test_a_vote_on_the_rule_is_not_a_vote_on_the_bill():
    assert roll_calls.bill_id("H RES", "780") is None and roll_calls.bill_id("H CON RES", "14") is None
    assert roll_calls.bill_id("H J RES", "20") == "hjres20" and roll_calls.bill_id("PN", "1429") is None
    assert not named("I voted against H.Res. 5, the rule.")


def test_a_number_from_an_earlier_congress_is_refused_for_the_whole_release():
    for text in (
            "In the 118th Congress, the House passed H.R. 2.", "The House passed H.R. 2 last Congress. We must pass H.R. 2 again.",
            "H.R. 2 (118th)", "H.R. 2 in the previous Congress", "In 2021, I voted against H.R. 1 on the floor.",
            "May 10, 2024: She introduced H.R. 1234.", "In November 2023, he voted for H.R. 22.",
            "Congress enacted relief (H.R. 1234, P.L. 116-20).", "H.R. 1234 \u2014 118th Congress (2023-2024) Example Act",
            "In February of 2024 they introduced S. 5.", "H.R. 7301, the Emergency Housing Protections and Relief Act of 2020",
            "the Example Relief Act of 2019 (H.R. 1234)",
            "H.R. 5376, the Build Back Better Act, passed.", "H.R. 1, the For the People Act"):
        assert not named(text), text


def test_a_date_of_this_congress_or_the_year_of_a_law_does_not_refuse_a_number():
    for text in (
            "In the 119th Congress, H.R. 22 passed.", "H.R. 22 amends the National Voter Registration Act.",
            "On March 9, 2026, the House passed H.R. 22.", "H.R. 1, the One Big Beautiful Bill Act",
            "New York\u2019s 14th Congressional District would lose under H.R. 1."):
        assert named(text), text
    # The year of a law or rule the bill would change says nothing about the bill.
    for text in ("H.R. 22 amends the National Voter Registration Act of 1993.", "H.R. 22 changes a law passed in 1993. It is overdue.",
                 "The rule was finalized in November 2024. H.J.Res. 42 would end it.",
                 "Today, the House passed H.R. 22.\n\nBACKGROUND: He introduced a similar bill in the 118th Congress, also H.R. 22."):
        assert named(text), text


def test_a_state_bill_is_refused():
    assert not named("The bipartisan HR 1 passed the New Mexico Legislature unanimously.")
    assert not named("The Alaska State House of Representatives adopted House Joint Resolution 31.")


def test_only_releases_dated_inside_the_congress_are_read():
    for day, read in (("2025-01-02", False), ("2025-01-03", True), ("2027-01-02", True), ("2027-01-03", False), ("", False)):
        assert bool(named("H.R. 1", day=day)) is read, day


def test_a_number_with_no_roll_call_is_ignored():
    assert not named("H.R. 9999") and named("H.R. 9999", bills={"hr9999": ""})


# --- the official files -----------------------------------------------------------------------------------

def house_xml(positions, *, bill="H R 1234", yea=None, nay=None, question="On Passage", number=10):
    count = lambda *words: sum(p[3] in words for p in positions)  # noqa: E731
    votes = "".join(f'<recorded-vote><legislator name-id="{i}" sort-field="{i}" party="{p}" state="{s}">x</legislator>'
                    f"<vote>{v}</vote></recorded-vote>" for i, p, s, v in positions)
    return (f"<rollcall-vote><vote-metadata><congress>119</congress><session>2nd</session><rollcall-num>{number}</rollcall-num>"
            f"<legis-num>{bill}</legis-num><vote-question>{question}</vote-question><vote-result>Passed</vote-result>"
            f"<action-date>8-Jan-2026</action-date><vote-desc>Example Act</vote-desc><vote-totals><totals-by-vote>"
            f"<yea-total>{count('Yea', 'Aye') if yea is None else yea}</yea-total>"
            f"<nay-total>{count('Nay', 'No') if nay is None else nay}</nay-total>"
            f"<present-total>{count('Present')}</present-total><not-voting-total>{count('Not Voting')}</not-voting-total>"
            f"</totals-by-vote></vote-totals></vote-metadata><vote-data>{votes}</vote-data></rollcall-vote>").encode()


FOUR = [("A000001", "D", "NY", "Aye"), ("A000002", "R", "TX", "No"), ("A000003", "I", "VT", "Present"),
        ("A000004", "D", "CA", "Not Voting")]


def test_positions_are_kept_word_for_word_through_the_compact_store():
    row = roll_calls.read_one(house_xml(FOUR), "house", 2, 10, "https://clerk.house.gov/evs/2026/roll010.xml", {})
    with tempfile.TemporaryDirectory() as tmp:
        assert roll_calls.write_store([row], Path(tmp)) == ["house-2026-01.json"]
        assert roll_calls.write_store([row], Path(tmp)) == []          # unchanged content writes nothing
        back, = roll_calls.load_store(Path(tmp))
    assert [tuple(m) for m in back["members"]] == FOUR
    assert (back["bill"], back["question"], back["title"], back["date"]) == ("hr1234", "On Passage", "Example Act", "2026-01-08")


def test_a_roll_call_that_does_not_add_up_is_refused():
    def refused(raw, number=10):
        try:
            roll_calls.read_one(raw, "house", 2, number, "u", {})
        except roll_calls.Refused:
            return True
        return False
    assert not refused(house_xml(FOUR))
    assert refused(house_xml(FOUR, yea=2)) and refused(house_xml(FOUR, nay=0))
    assert refused(house_xml(FOUR + [FOUR[0]])), "a member listed twice"
    assert refused(house_xml([*FOUR[:3], ("A000004", "D", "CA", "Maybe")])), "a position we do not know"
    assert refused(house_xml(FOUR), number=11), "the file of another vote"
    assert refused(b"<rollcall-vote>")


def test_a_stored_roll_call_that_was_altered_is_refused():
    row = roll_calls.read_one(house_xml(FOUR), "house", 2, 10, "u", {})
    content = roll_calls.pack([row])["house-2026-01.json"]
    content["rolls"][0]["cast"] = content["rolls"][0]["cast"].replace("A", "O")
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        (Path(tmp) / "house-2026-01.json").write_text(json.dumps(content), encoding="utf-8")
        assert roll_calls.load_store(Path(tmp)) == []


def test_the_committed_roll_calls_all_add_up():
    rows = roll_calls.load_store(roll_calls.SEED)
    stored = sum(len(json.loads(p.read_text(encoding="utf-8"))["rolls"]) for p in roll_calls.SEED.glob("*.json"))
    assert len(rows) == stored > 500
    assert {r["chamber"] for r in rows} == {"house", "senate"} and {r["congress"] for r in rows} == {119}
    assert all(r["url"].startswith(("https://clerk.house.gov/", "https://www.senate.gov/")) and len(r["sha256"]) == 64 for r in rows)
    known = ROSTER["offices"]
    for row in rows:
        # Everyone listed held a seat in that chamber that day. A member may still vote on the day a seat ends, and the
        # House prints XX as the state of a delegate, who votes only on amendments.
        for who, _party, state, _position in row["members"]:
            seats = [i for i in known[who]["intervals"] if i["start"] <= row["date"] <= (i.get("end_exclusive") or "9999")
                     and i["chamber"].lower() == row["chamber"]]
            assert seats, (row["url"], who)
            assert state in {i["state"] for i in seats} or (
                state == "XX" and all(i["voting_status"] == "nonvoting" for i in seats)), (row["url"], who, state)


def test_a_delegate_is_never_shown_with_the_state_code_xx():
    xml = house_xml([("A000008", "D", "XX", "Aye"), *FOUR[1:3]])
    roll = roll_calls.read_one(xml, "house", 2, 10, "https://clerk.house.gov/evs/2026/roll010.xml", {})
    member = built([release("A000008")], [roll])[1]["hr1234"]["members"][0]
    assert member["seats"] == [["D", "GU", "2026-01-08"]] and member["groups"][0]["positions"] == [[0, "Aye"]]


# --- whose release it is -------------------------------------------------------------------------------------

def _hosts_119():
    out = {}
    for who, office in ROSTER["offices"].items():
        seat = denominators.active_interval(office, DAY)
        host = attribution._host((seat or {}).get("official_url"))
        if host and host not in attribution._SHARED_HOSTS:
            out[who] = host
    return out


def test_no_member_is_ever_credited_with_a_release_on_a_namesakes_site():
    hosts, by_surname = _hosts_119(), defaultdict(list)
    for who in hosts:
        by_surname[document_families.surname_words(ROSTER["offices"][who]["name"])[-1]].append(who)
    pairs = [(a, b) for group in by_surname.values() for a in group for b in group if a != b]
    assert len(pairs) > 60
    for labelled, owner in pairs:
        row = {"member": {"bioguide": labelled}, "url": f"https://{hosts[owner]}/news/1", "published_at": DAY}
        assert words_votes.own_release(row, INDEX) in (owner, None), (labelled, owner)
    collins, kennedy = ("C001129", "C001035"), ("K000393", "K000402")
    for labelled, owner in (collins, kennedy):
        row = {"member": {"bioguide": labelled}, "url": f"https://www.{hosts[owner]}/n", "published_at": DAY}
        assert words_votes.own_release(row, INDEX) == owner


def test_leadership_and_unknown_sites_belong_to_no_member():
    for url in ("https://www.speaker.gov/x", "https://www.majorityleader.gov/x", "https://democrats.senate.gov/x",
                "https://example.com/x", "", None):
        assert words_votes.own_release({"member": {"bioguide": "J000299"}, "url": url, "published_at": DAY}, INDEX) is None


# --- the record -------------------------------------------------------------------------------------------------

def small_roster(**people):
    """{id: (name, party word, state, chamber, start, end)}"""
    return {"offices": {who: {"name": name, "intervals": [{
        "party": party, "state": state, "chamber": chamber, "start": start, "end_exclusive": end, "voting_status": voting,
        "official_url": f"https://{who.lower()}.{chamber.lower()}.gov"}]}
        for who, (name, party, state, chamber, start, end, voting) in people.items()}}


PEOPLE = small_roster(
    A000001=("Ann Zed", "Democrat", "NY", "House", "2025-01-03", "2027-01-03", "voting"),
    A000002=("Bob Alder", "Republican", "TX", "House", "2025-01-03", "2027-01-03", "voting"),
    A000003=("Cy Mott", "Independent", "VT", "House", "2025-01-03", "2027-01-03", "voting"),
    A000005=("Di Late", "Democrat", "AZ", "House", "2026-02-01", "2027-01-03", "voting"),
    A000006=("Ed Gone", "Republican", "OH", "House", "2025-01-03", "2025-12-01", "voting"),
    A000007=("Flo Upper", "Republican", "ME", "Senate", "2025-01-03", "2031-01-03", "voting"),
    A000008=("Gus Isle", "Democrat", "GU", "House", "2025-01-03", "2027-01-03", "nonvoting"))


def release(who, day="2026-01-09", text="I spoke about H.R. 1234 today.", **more):
    chamber = PEOPLE["offices"][who]["intervals"][0]["chamber"].lower()
    return {"id": f"{who}-{day}", "lane": 1, "syndicated": False, "joint_group": None, "title": f"Release {day}", "text": text,
            "published_at": day, "url": f"https://{who.lower()}.{chamber}.gov/news/{day}", "member": {"bioguide": who}, **more}


def built(statements, rolls=None):
    rolls = rolls or [roll_calls.read_one(house_xml(FOUR[:3]), "house", 2, 10, "https://clerk.house.gov/evs/2026/roll010.xml", {})]
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        words_votes.build(statements, Path(tmp), rolls=rolls, roster_table=PEOPLE)
        folder = Path(tmp) / "votes"
        records = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (folder / "bills").glob("*.json")}
        return json.loads((folder / "index.json").read_text(encoding="utf-8")), records, words_votes.member_rows("A000001", folder)


def test_two_records_side_by_side_and_the_gaps_said_plainly():
    everyone = [release(who) for who in PEOPLE["offices"] if who != "A000003"]
    index, records, rows = built(everyone)
    members = {m["bioguide"]: m for m in records["hr1234"]["members"]}
    group = {who: m["groups"][0] for who, m in members.items()}
    assert group["A000001"]["positions"] == [[0, "Aye"]] and group["A000002"]["positions"] == [[0, "No"]]
    # The senator, the member who had left and the one not yet in office had no vote of their own chamber near.
    assert {who: list(g.get("absent") or {}) for who, g in group.items()} == {"A000001": [], "A000002": [], "A000008": ["nonvoting"]}
    assert "A000003" not in members and records["hr1234"]["voted_without_release"] == 1
    assert index["bills"][0]["members"] == 3 and rows[0]["votes"][0]["position"] == "Aye"
    html = votes_page.bill_body(records["hr1234"])
    for words in ("Holds a nonvoting seat.", "1 other member voted", "On Passage", "January 8, 2026", "January 9, 2026",
                  "Only roll call votes are shown.", "means nothing about the member", "The gaps are not even between the parties.", "An AI read the releases in that test", "one of our own rules left it out", "voice vote or unanimous consent", "Only releases dated within 7 days"):
        assert words in html, words
    assert "Only roll call votes are shown, not votes taken without one" in votes_page.index_body(index)


def test_what_is_left_out():
    text = "I spoke about H.R. 1234 today."
    assert not built([release("A000001", syndicated=True)])[1]
    assert not built([release("A000001", lane=2)])[1]
    _index, records, _rows = built([release("A000001", url="https://a000002.house.gov/news/1")])
    assert not records, "a release on another member's site is credited to nobody"
    row = built([release("A000001", joint_group="g1", text=text + " And S. 5.")])[1]["hr1234"]["members"][0]["groups"][0]["releases"][0]
    assert row["joint"] is True and row["bills_named"] == 2 and "text" not in row and "quote" not in row


def test_a_news_article_copied_onto_a_members_site_is_not_their_release():
    def article(url, text, name="Jane Q. Doe-Smith"):
        return words_votes.press_article({"url": url, "text": text}, name)
    site_url = "https://doesmith.house.gov/"
    # The address decides nothing, either way. Real openings from one member's "in the news" folder, both kinds:
    for folder in ("media/in-the-news/1", "media/press-releases/1"):
        def bresnahan(text, folder=folder):
            return article("https://bresnahan.house.gov/" + folder, text, "Robert P. Bresnahan, Jr.")
        assert not bresnahan("WASHINGTON DC \u2014 On May 7, U.S. Representative Rob Bresnahan, Jr. (PA-08) released the following "
                             "statement after his legislation, H.R. 1286, passed.")
        assert not bresnahan("WASHINGTON, DC \u2014 On Thursday, June 5, the U.S. House passed Representative Bresnahan\u2019s bill, H.R. 2987.")
        assert bresnahan("TOBYHANNA \u2014 U.S. Rep. Rob Bresnahan Jr., on Monday said it is so.\n\n\u201cYes,\u201d said Bresnahan, R-Dallas Township.")
        assert bresnahan("TOBYHANNA, MONROE CO. (WOLF) \u2014 Veterans may soon find relief, thanks to H.R. 1286.")
        assert bresnahan("WILKES-BARRE \u2014 He voted for H.R. 1968.\n\n...")
        assert bresnahan("WILKES-BARRE \u2014 The bill, according to a news release from his office, is H.R. 5695.")
        assert article("https://www.heinrich.senate.gov/" + folder,
                       "For months, Democrats have.\n\nRanking member Martin Heinrich (D-N.M.) said Friday.", "Martin Heinrich")
    assert not article(site_url + "news/1", "WASHINGTON, D.C. \u2014 Today, Congresswoman Jane Doe-Smith, R-Hometown, voted Tuesday.")
    assert article(site_url + "news/1", "By Pat Reporter\n\nRep. Doe-Smith voted for H.R. 1234.")
    assert article(site_url + "news/1", "By Example County Leader\n\nToday, H.R. 1234 passed.")
    # A member's own column in a paper is still a reposted piece, and is treated like any other.
    assert article(site_url + "news/1", "By Rep. Jane Doe-Smith (Published in the Day)\n\nH.R. 1234 is here.")
    def headed(title, text="WASHINGTON \u2014 Today I voted for H.R. 1234."):
        return words_votes.press_article({"url": site_url, "title": title, "text": text}, "Jane Q. Doe-Smith")
    # The Chris Smith page of September 5, 2025, and other headlines that say what they are.
    assert headed("Brick | Shorebeat article on Smith-secured dredging funding'Bill to Purchase Dredge Boat, With Manasquan Inlet in Mind'")
    assert headed("ICYMI: Doe Op-Ed in the Washington Times") and headed("Column: Why I voted yes") and headed("A news story on H.R. 1234")
    assert headed("A vote", "This first appeared in the Example Times.")
    assert headed("Doe in the Example Times", "WASHINGTON \u2014 Rep. Doe-Smith penned an op-ed in the Example Times on H.R. 1234.")
    # Offices write releases about articles, with photos. Openings of real ones, both parties:
    for title, text in (
            ("Deluzio Statement on the Senate Amendment to H.R. 9237", "He has published several op-eds, held a press conference, and voted no."),
            ("KFF Health News Exclusive: Budzinski, Bennet, Sewell Demand Answers", "KFF Health News published an exclusive article on the letter."),
            ("Heinrich Uplifts Call from Descendants", "WASHINGTON \u2014 Senator Heinrich uplifted a New York Times article on H.J.Res. 140."),
            ("Kelly, Hirono Lead Bill", "Read Kelly\u2019s Arizona Republic op-ed: \u201cEnd vouchers\u201d\n\nToday, the senators introduced a bill."),
            ("Blumenthal, Senators Demand Answers", "\u201cWe write following the December 13 Washington Post article.\u201d"),
            ("ICYMI in the Day: Courtney Urges Passage", "He spoke for H.R. 2102. To read the full story, click here."),
            ("HYDE-SMITH WATCHES TRUMP SIGN RULES", "WHITE HOUSE PHOTO: President Trump signs.\n\nWASHINGTON, D.C. \u2013 She witnessed the signing."),
            ("A vote", "Today I voted for H.R. 1234. (Photo: Daniel Nee)")):
        assert not headed(title, text), title
    for title in ("House Votes on Articles of Impeachment", "Doe Backs Article V Convention", "Doe Statement on H.R. 1234", "The Story of a Bill"):
        assert not headed(title), title
    assert not headed("A vote", "Today I voted to end the rule published in November 2024.")
    assert not article(site_url + "media/press-releases/1", "By passing H.R. 1234 today, the House acted.")
    assert not article(site_url + "news/in-the-news-again-doe-smith", "WASHINGTON \u2014 Today I voted.")


def test_a_title_field_that_swallowed_the_release_keeps_its_first_part():
    row = words_votes.release_row({"id": "x", "published_at": DAY, "url": "https://a.house.gov/1", "member": {},
                                   "title": "A  Short\nTitle\n\nMarch 7 | Posted in\n\nWashington, D.C. ...", "text": ""}, 1)
    assert row["title"] == "A Short Title"


def test_a_release_that_names_a_masked_person_shows_its_date_only():
    masked = _suite.SUITE_FORMS[0]
    _index, records, _rows = built([release("A000001", text=f"I spoke about H.R. 1234 and {masked} today.")])
    row, = records["hr1234"]["members"][0]["groups"][0]["releases"]
    assert set(row) == {"date", "id", "withheld"}
    html = votes_page.bill_body(records["hr1234"])
    assert "Title and link not shown, for privacy." in html and "a000001.house.gov" not in html


def test_the_parties_are_interchangeable():
    swap = {"D": "R", "R": "D", "I": "I"}
    words = {"Democrat": "Republican", "Republican": "Democrat", "Independent": "Independent"}
    everyone = [release(who) for who in PEOPLE["offices"]]
    one = built(everyone)[1]["hr1234"]
    saved = json.loads(json.dumps(PEOPLE))
    try:
        for office in PEOPLE["offices"].values():
            for interval in office["intervals"]:
                interval["party"] = words[interval["party"]]
        flipped = [(i, swap[p], s, v) for i, p, s, v in FOUR[:3]]
        rolls = [roll_calls.read_one(house_xml(flipped), "house", 2, 10, "https://clerk.house.gov/evs/2026/roll010.xml", {})]
        other = built(everyone, rolls)[1]["hr1234"]
    finally:
        PEOPLE.clear()
        PEOPLE.update(saved)
    for member in other["members"]:
        member["seats"] = [[swap[p], s, d] for p, s, d in member["seats"]]
    for record in (one, other):
        for vote in record["votes"]:
            vote.pop("sha256")
    assert one == other


def test_a_member_who_changed_party_shows_both_with_dates():
    member = {"seats": [["R", "CA", "2025-01-09"], ["I", "CA", "2026-03-01"]]}
    assert votes_page._seat(member) == "R-CA; I-CA on March 1, 2026"


# --- the page ----------------------------------------------------------------------------------------------------

BANNED = re.compile(r"\b(support(?:s|ed|er)?|oppos\w+|score\w*|rank\w*|percent\w*|%|flip|hypocri\w*|contradict\w*|inconsisten\w*|"
                    r"despite|however|claim(?:s|ed)|but voted|agree(?:s|ment)?|most|only \d|party line|\u2014)\b|\u2014", re.I)


def test_no_verdict_word_and_everything_escaped():
    rows = [release("A000001"), release("A000002", title="<script>alert(1)</script> & more"),
            release("A000005", url="javascript:alert(1)")]
    index, records, _rows = built(rows)
    html = votes_page.bill_body(records["hr1234"]) + votes_page.index_body(index)
    assert "<script" not in html and "&lt;script&gt;" in html and 'href="javascript' not in html
    prose = re.sub(r"<style>.*?</style>|<[^>]+>", " ", html, flags=re.S)
    found = BANNED.search(prose)
    assert not found, found
    for tag in ('scope="col"', "<h1>", 'data-h="Recorded votes"', 'id="members"'):
        assert tag in html
    assert "not a vote on\nthe final bill" in html


def test_a_stage_vote_is_labelled_and_an_unclear_one_is_not():
    def stage(question, described=""):
        return votes_page.is_stage_vote({"question": question, "described": described})
    for question in ("On the Cloture Motion S. 5", "On Agreeing to the Amendment", "On Motion to Recommit", "On the Motion to Proceed S. 5",
                     "On the Amendment S.Amdt. 8 to S. 5", "On the Motion (Motion to Waive the Budget Act)"):
        assert stage(question), question
    for question in ("On Passage", "On Passage of the Bill H.R. 1", "On the Joint Resolution S.J.Res. 7",
                     "On Motion to Suspend the Rules and Pass, as Amended", "On Motion to Concur in the Senate Amendment"):
        assert not stage(question), question
    assert not stage("On the Motion S. 1353", "Motion to Concur in the House Amendment to S. 1353")


def test_a_stage_vote_says_in_words_what_it_was_on():
    def words(question, described="", noun="bill"):
        return votes_page.stage_words({"question": question, "described": described}, noun)
    before = " (a step before the vote on the bill)"
    assert words("On the Cloture Motion H.R. 6938", "Motion to Invoke Cloture: H.R. 6938") == "on ending debate" + before
    assert words("On Cloture on the Motion to Proceed S. 5") == "on ending debate about taking up the bill" + before
    assert words("On the Motion to Proceed S.J.Res. 7", noun="joint resolution") == (
        "on taking up the joint resolution (a step before the vote on the joint resolution)")
    assert words("On Motion to Recommit") == "on sending the bill to committee (not a vote on the bill itself)"
    assert words("On Agreeing to the Amendment") == "on an amendment (not a vote on the bill itself)"
    assert words("On Passage") == words("On Motion to Concur in the Senate Amendment") == ""
    for row in roll_calls.load_store(roll_calls.SEED):                  # every official question in the store
        vote = {"question": row["question"], "described": row.get("vote_title")}
        assert "a step in procedure" not in votes_page.stage_words(vote), row["question"]


def test_every_position_shown_carries_its_question_and_stage():
    """H.R. 1: more than three votes, most of them on amendments. Each row must stand on its own."""
    rolls = [r for r in roll_calls.load_store(roll_calls.SEED) if r["bill"] == "hr1"]
    who = next(m[0] for r in rolls if r["chamber"] == "senate" for m in r["members"])
    roster = denominators.load_roster()
    statement = {"id": "x", "published_at": DAY, "title": "T", "text": "H.R. 1", "url": "https://a.senate.gov/1", "member": {}}
    record = words_votes.bill_record("hr1", rolls, {who: [(statement, 1, tuple(i for i, r in enumerate(words_votes.in_order(rolls)) if r["chamber"] == "senate"))]}, roster_table=roster, surnames={})
    member, = record["members"]
    group, = member["groups"]
    for count in (len(group["positions"]), 1, 2, 3):
        shown = votes_page._positions({**group, "positions": group["positions"][:count]}, record["votes"])
        rows = re.findall(r"<li>.*?</li>", shown)
        assert len(rows) == count
        cast = sorted(group["positions"][:count], key=lambda item: votes_page.is_stage_vote(record["votes"][item[0]]))
        for (at, position), row in zip(cast, rows):
            vote = record["votes"][at]
            assert votes_page.esc(vote["question"]) in row and f">{position}<" in row
            stage = votes_page.stage_words(vote)
            assert bool(stage) == votes_page.is_stage_vote(vote) and f">{position}</span>{' ' + stage if stage else ''}<div" in row
    assert len(group["positions"]) > votes_page.SHOWN_POSITIONS
    assert any(votes_page.is_stage_vote(record["votes"][at]) for at, _p in group["positions"])


def beside(bill, who, day, rolls=None, roster=None):
    """The page record for one release of one member on real roll calls (or `rolls`), through the real rules for votes."""
    rolls = rolls or [r for r in roll_calls.load_store(roll_calls.SEED) if r["bill"] == bill]
    ordered, roster = words_votes.in_order(rolls), roster or ROSTER
    statement = {"id": "x", "published_at": day, "title": "T", "text": bill_mentions.label(bill), "url": "https://a.house.gov/1", "member": {}}
    near, why = words_votes.votes_near(statement, bill, ordered, words_votes._seat(roster, who, day)["chamber"])
    assert not why, why
    record = words_votes.bill_record(bill, rolls, {who: [(statement, 1, tuple(near))]}, roster_table=roster, surnames={})
    return record, record["members"][0]["groups"][0]


OTHERS = "Other recorded votes by this member on this bill"


def test_other_votes_on_the_bill_are_listed_whatever_their_date():
    """H.R. 7148: Beatty and McCollum voted Yea on January 22, 2026, and Nay on February 3 on the Senate's version."""
    for who, day in (("B001281", "2026-02-06"), ("M001143", "2026-01-31")):
        record, group = beside("hr7148", who, day)
        votes = record["votes"]
        assert [(votes[at]["date"], position) for at, position in group["positions"]] == [("2026-02-03", "Nay")]
        assert [(votes[at]["date"], votes[at]["number"], position, text) for at, position, text in group["others"]] == [
            ("2026-01-22", 43, "No", "earlier"), ("2026-01-22", 44, "No", "earlier"), ("2026-01-22", 45, "Yea", "earlier")]
        html = votes_page.bill_body(record)
        listed = html[html.index(OTHERS):html.index("</table>")]
        assert ">Yea</span> on passing the bill, on an earlier text<" in listed and "January 22, 2026" in listed
        assert 'href="https://clerk.house.gov/' in listed and "<details" not in listed


def house_roll(number, day, position, question="On Passage", result="Passed", chamber="house", who="A000001"):
    row = roll_calls.read_one(house_xml([(who, "D", "NY", position)], number=number, question=question), "house", 2, number,
                              f"https://clerk.house.gov/evs/2026/roll{number:03}.xml", {})
    return {**row, "date": day, "result": result, "chamber": chamber}


def test_votes_on_the_bill_come_first_and_are_never_folded():
    """H.R. 1: Fetterman and Murkowski had 18 votes on amendments and procedure on the day of the vote on passage."""
    def shown(bill, who, day):
        record, group = beside(bill, who, day)
        html = votes_page._positions({"positions": group["positions"]}, record["votes"])
        return html, [position for at, position in group["positions"] if not votes_page.is_stage_vote(record["votes"][at])]
    for who, day in (("F000479", "2025-07-01"), ("M001153", "2025-07-02")):
        html, final = shown("hr1", who, day)
        assert len(final) == 1 and html.startswith(f'<ul class="wv-l"><li><span class="wv-cast">{final[0]}</span><div class="wv-sub">On Passage')
        assert "<summary>18 on amendments or procedure</summary>" in html and html.index("On Passage") < html.index("<details")
        rolls = [int(n) for n in re.findall(r">Senate (\d+)<", html[html.index("<details"):])]
        assert len(rolls) == 18 and rolls == sorted(rolls)
    # A House member with three votes near the release: nothing folds, and the vote on the bill leads.
    html, _final = shown("hr7148", "M001143", "2026-01-22")
    assert "<details" not in html and re.findall(r">House (\d+)<", html) == ["45", "43", "44"]


def test_a_row_with_only_procedural_votes_shows_them_and_says_nothing_else():
    def row(count):
        rolls = [house_roll(n, f"2026-02-{n:02}", "No", "On Motion to Recommit", "Failed") for n in range(1, count + 1)]
        record, group = beside("hr1234", "A000001", "2026-02-05", rolls, PEOPLE)
        return votes_page._positions(group, record["votes"])
    assert "<details" not in row(3) and row(3).count("<li>") == 3
    assert row(5).startswith('<details class="wv-more"><summary>5 on amendments or procedure</summary>') and row(5).count("<li>") == 5
    for text in (row(3), row(5)):
        assert not re.search(r"no vote|did not vote|none", text, re.I)


def test_one_vote_prints_nothing_more():
    record, group = beside("hr1234", "A000001", "2026-01-09", [house_roll(10, "2026-01-08", "Aye")], PEOPLE)
    assert "others" not in group and OTHERS not in votes_page.bill_body(record)
    # A roll call that does not list the member adds nothing either.
    record, group = beside("hr1234", "A000001", "2026-01-09",
                           [house_roll(10, "2026-01-08", "Aye"), house_roll(40, "2026-03-08", "Aye", who="A000002")], PEOPLE)
    assert "others" not in group and OTHERS not in votes_page.bill_body(record)


def test_a_member_who_changed_chamber_keeps_the_votes_of_both():
    moved = small_roster(A000001=("Ann Zed", "Democrat", "NY", "House", "2025-01-03", "2026-02-01", "voting"))
    office = moved["offices"]["A000001"]
    office["intervals"].append({**office["intervals"][0], "chamber": "Senate", "start": "2026-02-01", "end_exclusive": "2031-01-03"})
    rolls = [house_roll(10, "2026-01-08", "Aye"), house_roll(11, "2026-03-08", "Nay", question="On Passage of the Bill H.R. 1234", chamber="senate")]
    record, group = beside("hr1234", "A000001", "2026-03-09", rolls, moved)
    assert group["positions"] == [[1, "Nay"]] and group["others"] == [[0, "Aye", None]]
    html = votes_page.bill_body(record)
    assert "House 10</a>" in html[html.index(OTHERS):] and "text<div" not in html          # no roll call shows a change


def test_other_votes_look_the_same_for_every_party_and_position():
    """Swap the party, or the positions, and nothing but those words changes. Long lists fold by kind of vote alone."""
    def page(party, first, second):
        rolls = [house_roll(n, f"2026-02-{n:02}", second, "On Agreeing to the Amendment", "Failed") for n in range(1, 6)]
        rolls += [house_roll(9, "2026-02-09", second), house_roll(30, "2026-03-08", first, "On Motion to Concur in the Senate Amendment")]
        for row in rolls:
            row["members"] = [[m[0], party, *m[2:]] for m in row["members"]]
        record, _group = beside("hr1234", "A000001", "2026-03-09", rolls, PEOPLE)
        html = votes_page.bill_body(record)
        return html[html.index("<tbody>"):html.index("</tbody>")]
    one = page("D", "Nay", "Yea")
    assert one.replace("D-NY", "R-NY") == page("R", "Nay", "Yea")
    assert re.sub(r">(?:Yea|Nay)<", "><", one) == re.sub(r">(?:Yea|Nay)<", "><", page("D", "Yea", "Yea"))
    assert "5 on amendments or procedure" in one and one.index("on passing the bill, on an earlier text") < one.index("<details")
    assert not BANNED.search(re.sub(r"<[^>]+>", " ", one))


def test_the_order_of_a_text_is_said_when_the_data_shows_it_and_not_otherwise():
    def relations(bill, rolls=None):
        rolls = words_votes.in_order(rolls or [r for r in roll_calls.load_store(roll_calls.SEED) if r["bill"] == bill])
        sides = bill_versions.text_sides(bill, rolls)
        return {(r["chamber"], r["number"]): bill_versions.text_relation(sides, at, len(rolls) - 1) for at, r in enumerate(rolls)}
    s5 = relations("s5")                                               # roll 6 adopted the amendment, roll 7 passed the bill
    assert s5["senate", 6] == "earlier" and s5["senate", 7] is None and s5["house", 23] is None
    assert relations("hr1")["house", 145] == "earlier"
    # The other chamber's change with no roll call of its own: a House vote of an earlier day was on the older text.
    concur = house_roll(30, "2026-03-08", "Nay", "On Motion to Concur in the Senate Amendment")
    assert relations("hr1234", [house_roll(9, "2026-02-09", "Yea"), concur])["house", 9] == "earlier"
    assert relations("hr1234", [house_roll(29, "2026-03-08", "Yea"), concur])["house", 29] is None
    assert relations("hr1234", [house_roll(9, "2026-02-09", "Yea"), house_roll(30, "2026-03-08", "Nay")])["house", 9] is None


def test_every_question_in_the_store_has_plain_words():
    for row in roll_calls.load_store(roll_calls.SEED):
        vote = {"question": row["question"], "described": row.get("vote_title")}
        assert votes_page.plain_words(vote).startswith("on ") and not BANNED.search(votes_page.plain_words(vote)), row["question"]


# --- is it the same law? ---------------------------------------------------------------------------------------------

def reviewed(bill, *texts, day="2026-12-28"):
    """The real roll calls on a bill, and one office per text."""
    rolls = [r for r in roll_calls.load_store(roll_calls.SEED) if r["bill"] == bill]
    found = {bill: {f"M{i}": [({"id": f"r{i}", "published_at": day, "title": "", "text": text}, 1)] for i, text in enumerate(texts)}}
    replaced, other = bill_versions.review(found, rolls)
    return replaced.get(bill), sorted(i for ids in (other.get(bill) or {}).values() for i in ids)


def test_a_release_that_gives_the_number_another_acts_name_is_left_out():
    farm = "This effort, officially The Farm, Food, and National Security Act of 2026, is designated H.R. 1 \u2013 a sign."
    assert reviewed("hr1", farm, "H.R. 1, the One Big Beautiful Bill Act, passed.", "I voted for H.R. 1.") == (None, ["r0"])
    nickname = "The One Big Beautiful Bill Act, also known as the Working Families Tax Cuts Act (H.R. 1), passed."
    assert reviewed("hr1", nickname, nickname, "H.R. 1, the Working Families Tax Cuts Act.") == (None, [])
    assert reviewed("hr4", "H.R. 4, the Recissions Act of 2025", "The Rescissions Act (H.R. 4)", "H.R. 4, the Rescissions Act") == (None, [])
    assert reviewed("hr4638", "The Federal Working Animal Protection Act (H.R. 4638)") == (None, [])      # its other official name


GRIFFITH = ("This week, the U.S. House of Representatives plans to vote on a series of bills to honor and help law enforcement agencies:"
            "\n\n- H.R. 5625 \u2013 Cashless Bail Reporting Act\n\n- H.R. 6260 \u2013 Keeping Violent Offenders Off Our Streets Act of 2025")


def test_a_list_is_read_in_both_orders():
    """The Griffith release: the name before H.R. 6260 belongs to the bill above it."""
    assert reviewed("hr6260", GRIFFITH) == (None, [])
    assert reviewed("hr6260", "Cashless Bail Reporting Act (H.R. 5625)\n\nKeeping Violent Offenders Off Our Streets Act (H.R. 6260)") == (None, [])
    assert reviewed("hr6260", "The Cashless Bail Reporting Act (H.R. 6260) passed.") == (None, ["r0"])


# --- is the release about the bill, at that time? -------------------------------------------------------------------

def test_a_sign_that_the_bill_is_older_in_a_neighboring_sentence_drops_the_match():
    sullivan = ("In June 2024, Sen. Sullivan joined Sen. Joe Manchin in introducing Congressional Review Act resolutions to overturn the "
                "rule. Sullivan was an original cosponsor of the Senate resolution, S.J. Res. 99.\n\nIn July 2025, he secured a provision.")
    bills = {"sjres99": "A joint resolution", "hr2024": "", "hr1234": ""}
    assert bill_mentions.named_bills("", sullivan, "2026-12-03", bills) == (set(), {"sjres99": "earlier_congress"})
    assert named("He backed it in the last Congress. H.R. 1234 is good.") == set()
    assert named("H.R. 1234 passed today. It passed the last Congress too.") == {"hr1234"}
    assert named("H.R. 1234 passed today, in 2026, for $2,019 or 202-225-2020.") == {"hr1234"}
    assert bill_mentions.named_bills("", "H.R. 2024 passed today.", "2026-12-03", bills)[0] == {"hr2024"}


def test_only_the_headline_and_the_first_paragraph_count():
    def central(text, title="", names=()):
        return bill_mentions.is_central(title, text, "hr1234", names)
    assert central("", "House passes H.R. 1234") and central("Today I introduced H.R. 1234, the X Act.")
    assert central("FOR IMMEDIATE RELEASE\nContact: Pat, 202-225-0000\nMarch 3, 2026\nA subheading with no full stop at all\n\n"
                   "WASHINGTON, D.C. \u2014 Today, the House passed H.R. 1234.")
    assert not central("I spoke today in the House of Representatives.\n\nI voted for H.R. 1234, and it passed.")
    assert not central("I spoke today in the House.", "A headline\n\nThe rest of the page, with H.R. 1234")
    assert central("The House passed the Example Relief Act.", names=["Example Relief Act of 2025"])
    assert not central("The House passed the Example Act for relief.", names=["Example Relief Act of 2025"])
    assert not central("I voted for H.R. 7, S. 5, and H.R. 1234.") and not central("", "Votes on H.R. 7, S. 5 and H.R. 1234")
    assert not bill_mentions.is_central("", GRIFFITH, "hr6260")


def test_teasers_of_other_releases_are_not_the_release():
    """The Finstad pages of July 22 and later: the text is the start of other releases."""
    teaser = ("WASHINGTON, D.C. \u2013 Congressman Brad Finstad (MN-01) released a statement following today\u2019s passage of H.R. 9770,...")
    page = ("Finstad Applauds House Passage of FY27 National Defense Authorization Act\n\nWASHINGTON, D.C. \u2013 Congressman Brad Finstad "
            "(MN-01), member of the House Armed Services Committee, released a...\n\nFinstad Votes to Keep Government Funded\n\n" + teaser)
    for text in (page, teaser):
        assert not bill_mentions.is_central("Finstad Celebrates New Sustainable Aviation Fuel Blending Facility", text, "hr9770")


def test_a_bill_in_a_timeline_bullet_does_not_count():
    """The Don Davis release of June 30, 2025, about a hospital bill."""
    text = ("WILLIAMSTON, N.C.\u2014Congressman Don Davis (NC-01) announced new legislation to support reopening facilities like Martin "
            "General Hospital as Rural Emergency Hospitals.\n\nMay 22, 2025: Congressman Davis joins a bipartisan coalition in voting "
            "against H.R. 1, the One Big Beautiful Bill Act, which would cut Medicaid.")
    title = "Congressman Don Davis Announces a Bill to Help Reopen Martin General Hospital"
    assert not bill_mentions.is_central(title, text, "hr1", ["One Big Beautiful Bill Act"])


def test_a_release_before_a_change_of_text_never_stands_beside_the_later_vote():
    """H.R. 1: the Senate changed the text on July 1, 2025, and the House voted on the new text on July 3."""
    rolls = words_votes.in_order([r for r in roll_calls.load_store(roll_calls.SEED) if r["bill"] == "hr1"])
    def near(day, chamber="house"):
        places, why = words_votes.votes_near({"published_at": day, "title": "", "text": "H.R. 1"}, "hr1", rolls, chamber)
        return why or {rolls[at]["date"] for at in places}
    assert near("2025-06-30") == "older_text" and near("2025-07-03") == {"2025-07-03"}
    # No roll call shows the day of the change: the day of the vote on the other chamber's amendment is used.
    vote = {"chamber": "house", "session": 1, "number": 1, "date": "2025-03-05", "question": "On Motion to Concur in the Senate Amendment"}
    def alone(day):
        return words_votes.votes_near({"published_at": day, "title": "", "text": ""}, "hr9", [vote], "house")
    assert alone("2025-03-04") == ([], "older_text") and alone("2025-03-05") == ([0], None)


def test_an_amendment_adopted_by_roll_call_is_a_change_of_text():
    """S. 5: the Senate adopted an amendment on January 20, 2025, and passed the amended bill the same day."""
    rolls = words_votes.in_order([r for r in roll_calls.load_store(roll_calls.SEED) if r["bill"] == "s5"])
    assert bill_versions.amended_dates(rolls) == ["2025-01-20"]         # not the 15th: that one amended the amendment
    def near(day, chamber="senate"):
        places, _why = words_votes.votes_near({"published_at": day, "title": "", "text": "S. 5"}, "s5", rolls, chamber)
        return {rolls[at]["date"] for at in places}
    assert max(near("2025-01-15")) == "2025-01-17" and near("2025-01-20") == {"2025-01-20"}
    assert near("2025-01-17", "house") == set() and near("2025-01-20", "house") == {"2025-01-22"}
    def one(question, result):
        return bill_versions.amended_dates([{"question": question, "result": result, "date": DAY}])
    assert one("On Agreeing to the Amendment", "Agreed to") == [DAY]
    assert one("On Agreeing to the Amendment", "Failed") == one("On Passage", "Passed") == one("On the Amendment S.Amdt. 9 to S. 5", "Amendment Rejected") == []


HIGGINS = ("WASHINGTON, D.C. \u2013 Congressman Clay Higgins (R-LA) released the following statement after this week\u2019s House passage of "
           "H.R. 9237, the Take Care of America\u2019s Veterans Act. The bill includes the Major Richard Star Act, which he cosponsored.\n\n"
           "House Republicans then passed H.R. 9237, the Take Care of America\u2019s Veterans Act, which delivers the Major Richard Star Act "
           "as part of a larger package.\n\nThis morning, he voted against H.R. 2102, a standalone version of the Major Richard Star Act.")


def test_a_release_that_puts_the_bill_inside_another_one_is_left_out():
    star, care = ["Major Richard Star Act"], ["Take Care of America\u2019s Veterans Act"]
    def inside(text, bill="hr2102", names=star):
        return bill_mentions.inside_another("Doe on the Major Richard Star Act", text, bill, names)
    assert inside(HIGGINS) and not inside(HIGGINS, "hr9237", care)      # it still counts for the bill that holds the other
    # The words of support or opposition, and the vote, change nothing.
    for ours in ("voted against", "voted for"):
        assert inside(HIGGINS.replace("voted against", ours))
    assert inside("The Major Richard Star Act (H.R. 2102) passed as part of H.R. 9237.")
    assert inside("H.R. 2102 was incorporated into H.R. 9237 last night.")
    # Another number alone is not enough, and neither is a list or a bill that holds something else.
    for text in ("I voted for H.R. 2102 and H.R. 9237.", "I voted for a series of bills, including H.R. 2102 and H.R. 9237.",
                 "My language from H.R. 9237 was included in H.R. 2102.", "H.R. 2102 includes H.R. 9237.",
                 "The bill includes the Major Richard Star Act."):
        assert not inside(text), text


def test_a_release_posted_twice_is_listed_once():
    """The Bresnahan pages on H.R. 1286: the office's release of May 19, 2025, and a paper's reprint of May 23."""
    body = ("On Monday, the House of Representatives passed the legislation of Representative Doe, H.R. 1234, the Example Act. The bill, which "
            "passed by a vote of 386 to 1, would simplify the forms that the department requires of veterans and of their survivors.")
    first = release("A000001", day="2026-01-08", text="WASHINGTON, D.C. \u2013 " + body)
    copy = release("A000001", day="2026-01-10", text="WASHINGTON, DC \u2014 " + body)
    other = release("A000001", day="2026-01-11", text="Today I spoke again about H.R. 1234 and why the Senate should take it up without delay.")
    for order in ([first, copy, other], [other, copy, first]):
        assert words_votes.copies(order) == {copy["id"]}
    _index, records, _rows = built([copy, other, first])
    shown = [r["id"] for g in records["hr1234"]["members"][0]["groups"] for r in g["releases"]]
    assert sorted(shown) == sorted([first["id"], other["id"]])
    assert words_votes.copies([first, {**copy, "published_at": "2026-01-20"}]) == set()       # not within a week
    # Two members with one joint text each keep their own.
    _index, records, _rows = built([first, release("A000002", day="2026-01-08", text=first["text"])])
    assert len(records["hr1234"]["members"]) == 2


def test_captured_text_is_never_quoted_even_when_it_is_teasers():
    """The Neal page on H.R. 33: the headline is right, and the captured text is the start of other stories."""
    teasers = "SPRINGFIELD, MA\u2014Ranking Member Doe released the following statement...\n\nby: Nick Antonakas, 22 News HOLYOKE, Mass. (WWLP) \u2013 President Trump announced Tuesday that U.S. military operations..."
    index, records, rows = built([release("A000001", title="Doe Statement on House Passage of H.R. 1234", text=teasers)])
    shown = votes_page.bill_body(records["hr1234"]) + votes_page.index_body(index) + json.dumps([records, rows])
    assert "Doe Statement on House Passage of H.R. 1234" in shown and "Antonakas" not in shown and "military operations" not in shown


def test_the_page_says_which_changes_of_text_it_can_see():
    words = " ".join(votes_page.limits().split())
    assert "an amendment adopted by roll call in either chamber" in words and "by voice vote, in committee, through a House rule, or as part of a motion to suspend the rules" in words


def test_a_release_stands_only_beside_votes_near_it_in_the_same_chamber():
    assert words_votes.WINDOW_DAYS == json.loads((config.REPO_ROOT / "evaluation" / "votes" / "window.json").read_text(encoding="utf-8"))["days_after"]
    def kept(*days, who="A000001"):
        return [r["date"] for rec in built([release(who, day, f"On {day} I spoke about H.R. 1234 today.") for day in days])[1].values()
                for m in rec["members"] for g in m["groups"] for r in g["releases"]]
    assert kept("2025-12-31", "2026-01-01", "2026-01-08", "2026-01-15", "2026-01-16") == ["2026-01-01", "2026-01-08", "2026-01-15"]
    assert kept("2026-01-09", who="A000007") == []                      # a senator, and a House vote


def test_a_release_after_a_change_of_text_never_stands_beside_the_older_vote():
    """H.R. 7147: one House roll call on January 22; the new text passed on April 30 with no recorded vote."""
    rolls = words_votes.in_order([r for r in roll_calls.load_store(roll_calls.SEED) if r["bill"] == "hr7147"])
    def near(day, text="The House passed H.R. 7147.", bill="hr7147", votes=rolls, chamber="house"):
        places, why = words_votes.votes_near({"published_at": day, "title": "", "text": text}, bill, votes, chamber)
        return [votes[at]["date"] for at in places] or why
    assert near("2026-01-23") == ["2026-01-22"]
    assert near("2026-04-30") == near("2026-05-05") == "not_near_a_vote"
    assert near("2026-01-24", "The House passed the Senate Amendment to H.R. 7147, by voice vote.") == "older_text"
    assert near("2026-01-24", "The Senate amendment to H.R. 4 and H.R. 7147 passed.") == ["2026-01-22"]
    vote = {"session": 2, "bill": "hr9", "title": ""}
    moved = [{**vote, "chamber": "house", "number": 1, "date": "2026-03-02", "question": "On Passage"},
             {**vote, "chamber": "senate", "number": 2, "date": "2026-03-04", "question": "On Passage of the Bill", "vote_title": "H.R. 9, as amended"}]
    text = "I voted on H.R. 9."
    assert near("2026-03-03", text, "hr9", moved) == ["2026-03-02"] and near("2026-03-05", text, "hr9", moved) == "older_text"
    assert near("2026-03-05", text, "hr9", moved, "senate") == ["2026-03-04"]


def test_releases_at_different_times_get_separate_rows():
    """H.R. 1: the House voted in May and again in July. Each release stands beside its own votes only."""
    rolls = words_votes.in_order([r for r in roll_calls.load_store(roll_calls.SEED) if r["bill"] == "hr1"])
    house = [r for r in rolls if r["chamber"] == "house"]
    who = next(m[0] for m in house[0]["members"] if m[0] in {x[0] for x in house[-1]["members"]})
    found = []
    for day in (house[0]["date"], house[-1]["date"]):
        s = {"id": day, "published_at": day, "title": "H.R. 1", "text": "", "url": "https://a.house.gov/1", "member": {}}
        found.append((s, 1, tuple(words_votes.votes_near(s, "hr1", rolls, "house")[0])))
    record = words_votes.bill_record("hr1", rolls, {who: found}, roster_table=denominators.load_roster(), surnames={})
    groups = record["members"][0]["groups"]
    assert len(groups) == 2 and len(record["votes"]) == len(rolls)
    for group in groups:
        for at, _position in group["positions"]:
            assert abs(int(record["votes"][at]["date"][5:7]) - int(group["releases"][0]["date"][5:7])) == 0


def test_only_a_name_tied_to_the_number_is_read():
    def names(text, bill="hr22"):
        return bill_versions.names_given("", text, bill)
    assert names("H.R. 22, the bipartisan SAVE Act, passed.") == {"SAVE Act"}
    assert names("The SAVE Act (H.R. 22) and the Laken Riley Act (H.R. 29) passed.") == {"SAVE Act"}
    assert names("the SAVE Act of 2025 (H.R. 22), Laken Riley Act (S. 5)") == {"SAVE Act"}
    for text in ("H.R. 22 and the Laken Riley Act passed.", "He voted for H.R. 22. The Clean Air Act stands.",
                 "H.R. 22, a Congressional Review Act measure", "H.R. 22 would amend the Clean Air Act"):
        assert names(text) == set(), text


def test_a_bill_whose_text_became_another_law_is_left_out_whole():
    parks = "Today, the House passed the bipartisan America the Beautiful Act (H.R. 6703)."
    assert reviewed("hr6703", parks, "H.R. 6703, the bipartisan America the Beautiful Act, as amended.")[0]
    assert reviewed("hr6703", parks, "H.R. 6703 passed.") == (None, ["r0"])                    # one office may have misprinted
    for bill in ("hr2347", "hr5334", "hr6500", "s1071", "s1318", "s1383"):                     # the official record alone
        assert reviewed(bill, f"I voted on {bill_mentions.label(bill)}.")[0], bill
    mocked = "H.R. 28, the Child Predator Empowerment Act"                                     # a taunt is not another law
    assert reviewed("hr28", mocked, mocked)[0] is None
    for bill in ("hr1", "hr22", "hr29", "s9", "hr5371", "hr7148"):
        assert reviewed(bill, f"I voted on {bill_mentions.label(bill)}.") == (None, []), bill


def test_a_bill_left_out_has_no_page_and_is_counted_on_the_index():
    rolls = [r for r in roll_calls.load_store(roll_calls.SEED) if r["bill"] == "hr2347"]
    index, records, _rows = built([release("A000001", text="I voted on H.R. 2347.")], rolls)
    assert not records and [row["label"] for row in index["left_out"]] == ["H.R. 2347"]
    html = votes_page.index_body(index)
    assert "1 bill left out" in html and "H.R. 2347." in html


# --- new roll calls ------------------------------------------------------------------------------------------------

def collected(files, folder, today="2026-01-20"):
    asked = []

    def get(url):
        asked.append(url)
        value = files.get(url)
        if isinstance(value, Exception):
            raise value
        return value
    saved = roll_calls.SEED
    roll_calls.SEED = Path(folder) / "no-seed"
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return words_votes.collect_new(Path(folder), today=today, get=get), asked
    finally:
        roll_calls.SEED = saved


def test_new_roll_calls_are_added_and_a_refusal_never_stops_the_rest():
    url = lambda n: roll_calls.house_url(2026, n)  # noqa: E731
    files = {url(1): house_xml(FOUR, number=1), url(2): house_xml(FOUR, yea=9, number=2), url(3): house_xml(FOUR, number=3)}
    with tempfile.TemporaryDirectory() as tmp:
        stats, _asked = collected(files, tmp)
        assert (stats["kept"], stats["refused"]) == (2, 1)
        files[url(2)] = house_xml(FOUR, number=2)                      # corrected at the source, then read again
        stats, _asked = collected(files, tmp)
        rows = roll_calls.load_store(Path(tmp) / "votes" / "roll-calls")
        assert [r["number"] for r in rows] == [1, 2, 3]
        assert json.loads((Path(tmp) / "votes" / "roll-calls-cursor.json").read_text())["house-2"] == {"last": 3, "refused": []}


def test_a_busy_server_ends_the_reading_and_keeps_what_was_read():
    url = lambda n: roll_calls.house_url(2026, n)  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        stats, asked = collected({url(1): house_xml(FOUR, number=1), url(2): roll_calls.Busy("403")}, tmp)
        assert stats["kept"] == 1 and url(3) not in asked


def test_the_next_congress_is_never_asked_for():
    with tempfile.TemporaryDirectory() as tmp:
        stats, asked = collected({}, tmp, today="2027-01-03")
        assert "skipped" in stats and asked == []


# --- off means off ---------------------------------------------------------------------------------------------------

def _site(with_votes: bool, on: bool) -> dict[str, bytes]:
    tmp = Path(tempfile.mkdtemp(prefix="onscript-votes-"))
    derived, out = tmp / "derived", tmp / "public"
    (derived / "days").mkdir(parents=True)
    if with_votes:
        rolls = [roll_calls.read_one(house_xml(FOUR[:3]), "house", 2, 10, "https://clerk.house.gov/evs/2026/roll010.xml", {})]
        with contextlib.redirect_stdout(io.StringIO()):
            words_votes.build([release("A000001")], derived, rolls=rolls, roster_table=PEOPLE)
    saved = (site.DERIVED, site.OUT, config.DERIVED, config.FEATURES["words_beside_votes"])
    try:
        site.DERIVED, site.OUT, config.DERIVED, config.FEATURES["words_beside_votes"] = derived, out, derived, on
        with contextlib.redirect_stdout(io.StringIO()):
            site.build_site()
    finally:
        site.DERIVED, site.OUT, config.DERIVED, config.FEATURES["words_beside_votes"] = saved
    return {p.relative_to(out).as_posix(): p.read_bytes() for p in out.rglob("*") if p.is_file()}


def test_the_flag_ships_off_and_off_is_byte_identical():
    assert config.FEATURES["words_beside_votes"] is False
    plain, holding = _site(False, False), _site(True, False)
    timed = re.compile(rb"\d{4}-\d\d-\d\dT[\d:.]+(?:Z|\+00:00)")
    assert plain.keys() == holding.keys() and not any(p.startswith("votes/") for p in plain)
    assert {k: timed.sub(b"T", v) for k, v in plain.items()} == {k: timed.sub(b"T", v) for k, v in holding.items()}
    assert b"votes/" not in plain["sitemap.xml"] and b"votes/index.html" not in plain["index.html"]


def test_on_writes_the_pages_the_link_and_the_sitemap_rows():
    on = _site(True, True)
    assert {"votes/index.html", "votes/hr1234.html"} <= on.keys()
    assert b"/votes/hr1234.html" in on["sitemap.xml"] and b"votes/index.html" in on["index.html"]
    early = _site(False, True)                                          # on, but nothing built yet
    assert "votes/index.html" not in early and not any(b"votes/index.html" in page for page in early.values())


def test_turning_the_flag_off_takes_the_published_pages_down():
    saved = site.OUT
    try:
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            site.OUT = Path(tmp)
            site.withdraw_votes()                                       # nothing published: nothing happens
            assert not list(Path(tmp).iterdir())
            (Path(tmp) / "votes").mkdir()
            for name in ("index.html", "hr1.html", "sjres7.html", "notes.html"):
                (Path(tmp) / "votes" / name).write_text("x", encoding="utf-8")
            site.withdraw_votes()
            assert [p.name for p in (Path(tmp) / "votes").iterdir()] == ["notes.html"]   # only pages this feature writes
            (Path(tmp) / "votes" / "notes.html").unlink()
            (Path(tmp) / "votes" / "hr1.html").write_text("x", encoding="utf-8")
            site.withdraw_votes()
            assert not (Path(tmp) / "votes").exists()
    finally:
        site.OUT = saved


def test_the_daily_run_touches_nothing_while_off():
    called = []
    saved, state = (words_votes.build, words_votes.collect_new), config.STATE
    words_votes.build = words_votes.collect_new = lambda *a, **k: called.append(a)
    try:
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            config.STATE = Path(tmp) / "state"
            build.build_derived([release("A000001")], {}, {}, Path(tmp), focus_day=DAY)
            assert not called and not (Path(tmp) / "votes").exists()
            config.FEATURES["words_beside_votes"] = True
            words_votes.build = lambda *a, **k: 1 / 0
            build.build_derived([release("A000001")], {}, {}, Path(tmp), focus_day=DAY)   # a failure is logged, not raised
            assert (Path(tmp) / "days" / f"{DAY}.json").exists()
    finally:
        config.FEATURES["words_beside_votes"] = False
        (words_votes.build, words_votes.collect_new), config.STATE = saved, state


def test_a_failure_never_prints_its_text_to_the_public_log():
    """An error's text can hold a headline or a name. Only its type may be logged."""
    root = Path(__file__).resolve().parents[1] / "pipeline"
    lines = [line for name in ("build.py", "site.py") for line in (root / name).read_text(encoding="utf-8").splitlines()
             if "[words-votes]" in line and "skip-and-log" in line]
    assert len(lines) == 2 and all("{type(e).__name__}" in line and "{e}" not in line for line in lines), lines
