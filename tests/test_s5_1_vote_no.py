"""S5.1 matcher failure fixtures (docs/12 section 1.12). Synthetic text only; no release is read."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "search"))

import s5_1_vote_no as S  # noqa: E402

REG = S.load_reg()
M = S.Matcher(REG)
NO = {"117-58": "no", "117-2": "no", "116-260": "yes"}
GOOD = ("Rep. Doe Announces $12 Million for Main Street Bridge",
        "Today Rep. Doe announced $12 million for the Main Street bridge. "
        "The grant is funded through the Infrastructure Investment and Jobs Act.")


def mark(title, text, pl="117-58", sides=NO):
    c = M.classify(title, text, pl, sides)
    return c and c["mark"]


def test_plain_credit_counts():
    assert mark(*GOOD) == "COUNTED"


def test_same_text_without_the_law_is_no_match():
    assert mark(GOOD[0], "Today Rep. Doe announced $12 million for the bridge.") is None


def test_criticism_is_not_counted():
    t = "The grant is funded through the Infrastructure Investment and Jobs Act, a reckless spending spree."
    assert mark(GOOD[0], "Rep. Doe announced a $12 million grant. " + t) == "CRITICAL"


def test_letter_and_vote_statements_are_not_announcements():
    assert mark("Doe Votes Against Infrastructure Bill Funding", GOOD[1]) == "NOT_AN_ANNOUNCEMENT"
    assert mark("Doe Leads Letter on Bridge Grants", GOOD[1]) == "NOT_AN_ANNOUNCEMENT"


def test_own_request_is_marked_not_counted():
    assert mark(GOOD[0], GOOD[1] + " This was a Community Project Funding request.") == "OWN_REQUEST"


def test_open_application_is_marked_not_counted():
    assert mark(GOOD[0], GOOD[1] + " Applications are due May 1.") == "AVAILABILITY"


def test_program_funded_by_a_law_the_member_supported_is_not_counted():
    t = ("Doe Announces $2 Million for Theater", "Doe announced $2 million from the Shuttered Venue Operators Grant program.")
    assert mark(*t, pl="117-2") == "OTHER_LAW"
    assert mark(*t, pl="117-2", sides={"117-2": "no", "116-260": "no"}) == "COUNTED"


def test_program_only_evidence_counts():
    assert mark("Doe Announces School Bus Grant", "Doe announced $1 million under the Clean School Bus Program.") == "COUNTED"


def test_abbreviations_do_not_split_the_linking_sentence():
    t = "Rep. Doe announced a $3 million grant from the U.S. Department of Transportation's Safe Streets and Roads for All program."
    assert mark("Doe Announces $3 Million", t) == "COUNTED"
    assert mark("Doe Announces $3 Million", "Doe announced $3 million funded by H.R. 1 for clinics.", "119-21", {"119-21": "no"}) == "COUNTED"


def test_neutral_words_are_not_criticism():
    a = "Doe announced $1 million from the Environmental and Climate Justice Block Grants."
    b = "Doe announced $1 million through the Infrastructure Investment and Jobs Act to rebuild after the devastating storm."
    assert mark("Doe Announces $1 Million", a, "117-169", {"117-169": "no"}) == "COUNTED"
    assert mark("Doe Announces $1 Million", b) == "COUNTED"


def test_own_no_vote_is_a_flag_not_a_mark():
    c = M.classify(GOOD[0], GOOD[1] + " Doe voted against the law.", "117-58", NO)
    assert c["mark"] == "COUNTED" and c["disclosed_no"]


def test_attack_release_is_not_comparable():
    c = M.classify("Doe on the Infrastructure Law", "The infrastructure investment and jobs act wastes funding.", "117-58", NO)
    assert not c["comparable"]


def test_both_parties_get_the_same_answer():
    """The matcher never receives a party, so a swap cannot change a verdict."""
    import inspect
    assert "party" not in inspect.signature(S.Matcher.classify).parameters
    assert "party" not in inspect.getsource(S.Matcher)


def test_no_vote_requires_no_on_every_part_and_votes_file_matches_registration():
    if S.VOTES_PATH.exists():
        import json
        v = json.loads(S.VOTES_PATH.read_text(encoding="utf-8"))["laws"]
        assert set(v) == {L["public_law"] for L in REG["laws"]}
        assert {s for x in v.values() for _, s in x["members"].values()} == {"yes", "no"}


def test_stimulus_checks_and_vague_credit_do_not_count():
    t = "Doe is highlighting $1,400 Economic Impact Payments received through the American Rescue Plan."
    assert mark("Doe Highlights $1,400 Checks", t, "117-2", {"117-2": "no"}) == "NO_LINK"
    assert mark("Doe Celebrates Air Travel", "Doe welcomed the investment from the One Big Beautiful Bill.", "119-21", {"119-21": "no"}) == "NOT_AN_ANNOUNCEMENT"
