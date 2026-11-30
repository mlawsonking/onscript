"""S74-21 Package 1 (R-74.37): the quote checks accept ordinary closing punctuation, and nothing else.

The counted-phrase and sentence-mapping checks rejected a line whose period sat inside the closing
quotation mark: all 66 verifier-clean deterministic lines in the record failed with one period moved
inside (S74-20 B). Every quote comparison now goes through verify.quote_text, which ignores at most
one "." or "," before the closing mark, and a sentence may end after a closing quotation mark.

The stats below are real committed records (days/<day>.json at main e5d00aa4), reduced to the fields
the checks read and pinned as literals (docs/37 rules 2 and 3).
"""
from __future__ import annotations

import json

from pipeline import contracts, distill, verify

DAYS = {
    ("2026-07-27", "D"): {"schema_version": 2, "day": "2026-07-27", "statements": 72,
        "claim_ids": ["2026-07-27-D-00"],
        "talking_points": [{"claim_id": "2026-07-27-D-00", "claim_type": "phrase_claim",
                            "label": "ron wyden and jeff merkley", "quote": "Ron Wyden and Jeff Merkley",
                            "members": 3}],
        "selected_claims": [{"claim_id": "2026-07-27-D-00"}],
        "top_phrase": {"text": "make it easier", "members": 6}},
    ("2026-11-19", "R"): {"schema_version": 2, "day": "2026-11-19", "statements": 73,
        "claim_ids": ["2026-11-19-R-00", "2026-11-19-R-03"],
        "talking_points": [{"claim_id": "2026-11-19-R-00", "claim_type": "phrase_claim",
                            "label": "the bipartisan american affordability",
                            "quote": "the Bipartisan American Affordability", "members": 5},
                           {"claim_id": "2026-11-19-R-03", "claim_type": "phrase_claim",
                            "label": "on the senate floor", "quote": "on the Senate floor", "members": 3}],
        "selected_claims": [{"claim_id": "2026-11-19-R-00"}, {"claim_id": "2026-11-19-R-03"}],
        "top_phrase": {"text": "the federal permitting", "members": 7}},
    ("2026-09-16", "D"): {"schema_version": 2, "day": "2026-09-16", "statements": 195,
        "claim_ids": ["2026-09-16-D-03", "2026-09-16-D-05"],
        "talking_points": [{"claim_id": "2026-09-16-D-03", "claim_type": "phrase_claim",
                            "label": "action to address risks posed",
                            "quote": "action to address risks posed", "members": 3},
                           {"claim_id": "2026-09-16-D-05", "claim_type": "phrase_claim",
                            "label": "million in federal funding", "quote": "million in federal funding",
                            "members": 3}],
        "selected_claims": [{"claim_id": "2026-09-16-D-03"}, {"claim_id": "2026-09-16-D-05"}],
        "top_phrase": {"text": "this bipartisan bill", "members": 12}},
}


# The deterministic composites the pipeline renders from those stats (distill._compose_dry on the
# full committed stats), pinned as literals.
BASE = {
    ("2026-07-27", "D"): 'Today 72 of us released statements. 3 of us carried "Ron Wyden and Jeff Merkley". '
                         'Our most synchronized phrase, used by 6 of us: make it easier.',
    ("2026-11-19", "R"): 'Today 73 of us released statements. 5 of us carried "the Bipartisan American '
                         'Affordability". 3 of us carried "on the Senate floor". Our most synchronized '
                         'phrase, used by 7 of us: the federal permitting.',
    ("2026-09-16", "D"): 'Today 195 of us released statements. 3 of us carried "action to address risks '
                         'posed". 3 of us carried "million in federal funding". Our most synchronized '
                         'phrase, used by 12 of us: this bipartisan bill.',
}

def _verify(text, stats):
    return verify.verify_daily_line({"composite": text}, json.dumps(stats), stats=stats)


def test_the_real_lines_pass_with_their_period_or_comma_inside_the_quotes():
    for (day, party), stats in DAYS.items():
        base = BASE[(day, party)]
        assert _verify(base, stats) == (True, []), (day, party)
        inside = base.replace('". ', '." ')            # every period moved inside its quotes
        assert inside != base
        assert _verify(inside, stats) == (True, []), (day, party, inside)
        comma = base.replace('". ', ',". ', 1)          # a comma inside the first closing mark
        assert _verify(comma, stats) == (True, []), (day, party, comma)


def test_near_misses_keep_failing():
    stats = DAYS[("2026-07-27", "D")]
    good = 'Today 72 of us released statements. 3 of us carried "Ron Wyden and Jeff Merkley."'
    assert _verify(good, stats)[0]
    refused = {
        "a letter differs": '3 of us carried "Ron Wyden and Jeff Merkly."',
        "a word differs": '3 of us carried "Ron Wyden and Jeff Markey."',
        "a digit is added": '3 of us carried "Ron Wyden and Jeff Merkley 2."',
        "the phrase is extended": '3 of us carried "Ron Wyden and Jeff Merkley today."',
        "a word is added before": '3 of us carried "Senators Ron Wyden and Jeff Merkley."',
        "a question mark": '3 of us carried "Ron Wyden and Jeff Merkley?"',
        "an exclamation mark": '3 of us carried "Ron Wyden and Jeff Merkley!"',
        "a semicolon": '3 of us carried "Ron Wyden and Jeff Merkley;"',
        "two periods": '3 of us carried "Ron Wyden and Jeff Merkley.."',
        "a different phrase": '3 of us carried "make it easier."',
    }
    for name, line in refused.items():
        ok, reasons = _verify(f"Today 72 of us released statements. {line}", stats)
        assert not ok, (name, reasons)


def test_the_normalizer_is_exact_and_shared():
    assert verify.QUOTE_CLOSING_PUNCTUATION == (".", ",")
    assert verify.quote_text("Ron Wyden and Jeff Merkley.") == verify.quote_text("Ron Wyden and Jeff Merkley")
    assert verify.quote_text("Ron Wyden and Jeff Merkley,") == "ron wyden and jeff merkley"
    assert verify.quote_text("Ron Wyden and Jeff Merkley..") == "ron wyden and jeff merkley."
    assert verify.quote_text("Ron Wyden and Jeff Merkley?") == "ron wyden and jeff merkley?"
    import inspect
    src = inspect.getsource(verify.verify_daily_line) + inspect.getsource(verify.quotes_bound_to_talking_points) \
        + inspect.getsource(verify.quotes_grounded)
    assert src.count("quote_text(") >= 5
    assert "_norm(match.group(1)" not in src


def test_a_sentence_ends_after_a_closing_quotation_mark():
    parts = contracts.sentence_parts('3 of us carried "A b c." Our most synchronized phrase: x.')
    assert parts == ['3 of us carried "A b c."', "Our most synchronized phrase: x."]
    assert distill.STRUCTURED_COMPOSITE_VERSION == "structured-composite-v3"
