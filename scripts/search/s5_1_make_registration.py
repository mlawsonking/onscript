"""Writes data/reference/search/s5_1-registration.json (docs/41). Run once; the JSON is the frozen artifact."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
H, S = "house", "senate"


def law(pl, name, enacted, votes, aliases, programs=()):
    return {"public_law": pl, "name": name, "enacted": enacted, "votes": votes, "aliases": list(aliases),
            "programs": list(programs)}


def omni(year, extra=()):
    """Names an omnibus goes by. Only names that carry the year: a bare 'the omnibus' is not matched."""
    y2 = year[2:]
    return [rf"consolidated appropriations act,? (?:of |for )?(?:fiscal year |fy ?)?{year}",
            rf"(?:fy ?|fiscal year )(?:{year}|{y2}) (?:omnibus|consolidated appropriations|government funding (?:bill|package|law)|appropriations (?:package|law))",
            rf"{year} omnibus", *extra]


LAWS = [
    law("113-2", "Disaster Relief Appropriations Act, 2013 (Sandy)", "2013-01-29", {H: [[2013, 23]], S: [113, 1, 4]},
        [r"disaster relief appropriations act", r"sandy recovery improvement act", r"sandy (?:supplemental|relief (?:bill|act|package|law)|aid (?:bill|package))"]),
    law("113-76", "Consolidated Appropriations Act, 2014", "2014-01-17", {H: [[2014, 21]], S: [113, 2, 13]}, omni("2014")),
    law("113-79", "Agricultural Act of 2014", "2014-02-07", {H: [[2014, 31]], S: [113, 2, 21]},
        [r"agricultur(?:al|e) act of 2014", r"2014 farm bill"]),
    law("113-235", "Consolidated and Further Continuing Appropriations Act, 2015", "2014-12-16", {H: [[2014, 563]], S: [113, 2, 354]},
        omni("2015", [r"consolidated and further continuing appropriations act"])),
    law("114-94", "FAST Act", "2015-12-04", {H: [[2015, 673]], S: [114, 1, 331]},
        [r"\bfast act\b", r"fixing america.?s surface transportation"]),
    law("114-113", "Consolidated Appropriations Act, 2016", "2015-12-18", {H: [[2015, 705]], S: [114, 1, 339]}, omni("2016")),
    law("114-223", "Continuing Appropriations and Zika Response and Preparedness Act (FY2017)", "2016-09-29",
        {H: [[2016, 573]], S: [114, 2, 151]}, [r"zika response and preparedness (?:appropriations )?act"]),
    law("114-254", "Further Continuing and Security Assistance Appropriations Act, 2017", "2016-12-10",
        {H: [[2016, 620]], S: [114, 2, 161]}, [r"further continuing and security assistance appropriations act"]),
    law("115-31", "Consolidated Appropriations Act, 2017", "2017-05-05", {H: [[2017, 249]], S: [115, 1, 121]}, omni("2017")),
    law("115-56", "Supplemental Appropriations for Disaster Relief Requirements Act, 2017 (Harvey)", "2017-09-08",
        {H: [[2017, 480]], S: [115, 1, 192]}, [r"(?<!additional )supplemental appropriations for disaster relief requirements"]),
    law("115-72", "Additional Supplemental Appropriations for Disaster Relief Requirements Act, 2017", "2017-10-26",
        {H: [[2017, 566]], S: [115, 1, 248]}, [r"additional supplemental appropriations for disaster relief requirements act"]),
    law("115-123", "Bipartisan Budget Act of 2018", "2018-02-09", {H: [[2018, 69]], S: [115, 2, 31]},
        [r"bipartisan budget act of 2018"]),
    law("115-141", "Consolidated Appropriations Act, 2018", "2018-03-23", {H: [[2018, 127]], S: [115, 2, 63]}, omni("2018")),
    law("115-334", "Agriculture Improvement Act of 2018", "2018-12-20", {H: [[2018, 434]], S: [115, 2, 259]},
        [r"agriculture improvement act", r"2018 farm bill"]),
    law("116-6", "Consolidated Appropriations Act, 2019", "2019-02-15", {H: [[2019, 87]], S: [116, 1, 26]}, omni("2019")),
    law("116-20", "Additional Supplemental Appropriations for Disaster Relief Act, 2019", "2019-06-06",
        {H: [[2019, 232]], S: [116, 1, 129]},
        [r"additional supplemental appropriations for disaster relief act", r"2019 disaster (?:relief|supplemental)"]),
    law("116-93", "Consolidated Appropriations Act, 2020", "2019-12-20", {H: [[2019, 690]], S: [116, 1, 428]},
        [r"(?<!further )consolidated appropriations act,? (?:of )?2020"]),
    law("116-94", "Further Consolidated Appropriations Act, 2020", "2019-12-20", {H: [[2019, 689]], S: [116, 1, 415]},
        [r"further consolidated appropriations act,? (?:of )?2020"]),
    law("116-127", "Families First Coronavirus Response Act", "2020-03-18", {H: [[2020, 102]], S: [116, 2, 76]},
        [r"families first (?:coronavirus|act|legislation)"]),
    law("116-152", "Great American Outdoors Act", "2020-08-04", {H: [[2020, 155]], S: [116, 2, 121]},
        [r"great american outdoors act"], [["Legacy Restoration Fund", r"legacy restoration fund"]]),
    law("116-260", "Consolidated Appropriations Act, 2021", "2020-12-27", {H: [[2020, 250], [2020, 251]], S: [116, 2, 289]},
        omni("2021", [r"coronavirus response and relief supplemental appropriations act", r"\bcrrsaa?\b"]),
        [["Shuttered Venue Operators Grant", r"shuttered venues? operators?"],
         ["Emergency Rental Assistance", r"emergency rental assistance program"]]),
    law("117-2", "American Rescue Plan Act", "2021-03-11", {H: [[2021, 72]], S: [117, 1, 110]},
        [r"american rescue plan", r"\barpa (?:funds?|funding|money|dollars|grants?)\b", r"\barp act\b"],
        [["State/Local Fiscal Recovery Funds", r"(?:state|local)[\w\s,/&-]{0,25}fiscal recovery funds?"],
         ["Capital Projects Fund", r"coronavirus capital projects fund|capital projects fund"],
         ["Restaurant Revitalization Fund", r"restaurant revitalization"],
         ["Homeowner Assistance Fund", r"homeowner assistance fund"],
         ["Shuttered Venue Operators Grant", r"shuttered venues? operators?"],
         ["Emergency Rental Assistance", r"emergency rental assistance program"]]),
    law("117-43", "Extending Government Funding and Delivering Emergency Assistance Act", "2021-09-30",
        {H: [[2021, 311]], S: [117, 1, 397]},
        [r"extending government funding and delivering emergency assistance act", r"disaster relief supplemental appropriations act,? 2022"]),
    law("117-58", "Infrastructure Investment and Jobs Act", "2021-11-15", {H: [[2021, 369]], S: [117, 1, 314]},
        [r"infrastructure investment (?:and|&) jobs act", r"\biija\b", r"bipartisan infrastructure (?:law|bill|act|package|deal|framework|investment)",
         r"infrastructure (?:law|bill|act|package) (?:passed|signed|enacted) (?:in|last)"],
        [["BEAD", r"broadband,? equity,? access,?(?: and|,? &)? deployment|\bbead (?:program|funding|funds|grant|money|allocation)"],
         ["Safe Streets and Roads for All", r"safe streets (?:and|&) roads for all|\bss4a\b"],
         ["Clean School Bus Program", r"clean school bus"],
         ["Bridge Investment Program", r"bridge investment program"],
         ["NEVI", r"national electric vehicle (?:infrastructure|formula)|\bnevi\b"],
         ["Charging and Fueling Infrastructure", r"charging and fueling infrastructure"],
         ["Reconnecting Communities", r"reconnecting communities"],
         ["Rural Surface Transportation Grant", r"rural surface transportation grant"],
         ["Mega / National Infrastructure Project Assistance", r"national infrastructure project assistance"],
         ["Airport Terminal Program", r"airport terminals? program"],
         ["Railroad Crossing Elimination", r"railroad crossing elimination"],
         ["SMART grants", r"strengthening mobility and revolutionizing"],
         ["PROTECT", r"promoting resilient operations"],
         ["State and Local Cybersecurity Grant", r"state and local cybersecurity grant"],
         ["Clean hydrogen hubs", r"regional clean hydrogen hubs?"]]),
    law("117-103", "Consolidated Appropriations Act, 2022", "2022-03-15", {H: [[2022, 65], [2022, 66]], S: [117, 2, 78]}, omni("2022")),
    law("117-159", "Bipartisan Safer Communities Act", "2022-06-25", {H: [[2022, 299]], S: [117, 2, 242]},
        [r"bipartisan safer communities act", r"safer communities act"]),
    law("117-167", "CHIPS and Science Act", "2022-08-09", {H: [[2022, 404]], S: [117, 2, 271]},
        [r"chips (?:and|&|\+) science", r"\bchips act\b", r"chips for america (?:act|fund)"],
        [["Tech Hubs", r"regional technology and innovation hubs?|\btech hubs? (?:program|designation|funding|grant)"],
         ["Recompete Pilot Program", r"recompete pilot"]]),
    law("117-169", "Inflation Reduction Act", "2022-08-16", {H: [[2022, 420]], S: [117, 2, 325]},
        [r"inflation reduction act"],
        [["Greenhouse Gas Reduction Fund", r"greenhouse gas reduction fund"],
         ["Climate Pollution Reduction Grants", r"climate pollution reduction grants?"],
         ["Environmental and Climate Justice Block Grants", r"environmental and climate justice block grants?"],
         ["Neighborhood Access and Equity", r"neighborhood access and equity"],
         ["Clean Heavy-Duty Vehicles", r"clean heavy-duty vehicles? (?:grant|program)"]]),
    law("117-328", "Consolidated Appropriations Act, 2023", "2022-12-29", {H: [[2022, 549]], S: [117, 2, 421]}, omni("2023")),
    law("118-42", "Consolidated Appropriations Act, 2024", "2024-03-09", {H: [[2024, 64]], S: [118, 2, 84]},
        [r"(?<!further )consolidated appropriations act,? (?:of )?2024"]),
    law("118-47", "Further Consolidated Appropriations Act, 2024", "2024-03-23", {H: [[2024, 102]], S: [118, 2, 114]},
        [r"further consolidated appropriations act,? (?:of )?2024"]),
    law("118-63", "FAA Reauthorization Act of 2024", "2024-05-16", {H: [[2024, 200]], S: [118, 2, 162]},
        [r"faa reauthorization act", r"2024 faa reauthorization"]),
    law("118-158", "American Relief Act, 2025", "2024-12-21", {H: [[2024, 517]], S: [118, 2, 339]},
        [r"american relief act", r"disaster relief supplemental appropriations act,? 2025"]),
    law("119-4", "Full-Year Continuing Appropriations and Extensions Act, 2025", "2025-03-15", {H: [[2025, 70]], S: [119, 1, 133]},
        [r"full.year continuing (?:appropriations|resolution)"]),
    law("119-21", "One Big Beautiful Bill Act", "2025-07-04", {H: [[2025, 190]], S: [119, 1, 372]},
        [r"one big,? beautiful bill", r"big,? beautiful (?:bill|law|act)", r"\bobbba?\b", r"working families tax cuts?", r"\bh\.? ?r\.? ?1\b(?!\d)"],
        [["Rural Health Transformation", r"rural health transformation"],
         ["FIFA World Cup grants", r"fifa world cup grant program"],
         ["State Border Security Reinforcement Fund", r"state border security reinforcement"]]),
    law("119-37", "Continuing Appropriations, Agriculture, Legislative Branch, Military Construction and VA Act, 2026", "2025-11-12",
        {H: [[2025, 285]], S: [119, 1, 618]},
        [r"continuing appropriations,? agriculture,? legislative branch"]),
    law("119-74", "Commerce, Justice, Science; Energy and Water; Interior and Environment Appropriations Act, 2026", "2026-01-23",
        {H: [[2026, 7]], S: [119, 2, 11]},
        [r"commerce,? justice,? science;? (?:and )?energy and water development"]),
    law("119-75", "Consolidated Appropriations Act, 2026", "2026-02-03", {H: [[2026, 53]], S: [119, 2, 20]}, omni("2026")),
    law("119-98", "Secure America Act", "2026-06-10", {H: [[2026, 214]], S: [119, 2, 163]}, [r"secure america act"]),
    law("119-101", "21st Century ROAD to Housing Act", "2026-07-11", {H: [[2026, 224]], S: [119, 2, 182]},
        [r"road to housing act"]),
]

RULES = {
    "money": r"\$ ?\d[\d,.]*|\b(?:million|billion)\b|\bgrants?\b|\bfunding\b|\bfunds?\b|\bawards?\b|\bawarded\b|\binvestments?\b",
    "announce_verb": r"\bannounc\w+|\baward(?:s|ed|ing)?\b|\bsecur(?:es|ed|ing)\b|\breceiv(?:e|es|ed|ing)\b|\bdeliver(?:s|ed|ing)\b|\bapplaud\w*|\bcelebrat\w+|\bwelcom\w+|\bhighlight\w*|\bunveil\w*|\ballocat\w+|\bcoming to\b|\bbring(?:s|ing)\b|\bheaded to\b|\bheading to\b",
    "source_cue": r"\bthrough\b|\bunder\b|\bfrom\b|\bvia\b|\bby\b|\bpart of\b|\bthanks to\b|\bbecause of\b|\bmade (?:possible|available)\b|\bprovided\b|\bfunded\b|\bauthorized\b|\bcreated\b|\bestablished\b|\bincluded in\b|\bappropriated\b|\bincludes?\b",
    "title_exclude": r"\bletter\b|\burg(?:e|es|ing)\b|\bcall(?:s|ing)? (?:on|for)\b|\bdemand\w*|\bintroduc\w+|\breintroduc\w+|\bvot(?:e|es|ed|ing)\b|\bpress(?:es|ed)? (?:for|on)\b|\bhearing\b|\bslams?\b|\bblasts?\b|\bcondemn\w*|\boppos\w+|\brepeal\w*|\bquestions?\b|\binvestigat\w+|\bnewsletter\b|\bweekly\b|\bop-?ed\b",
    "critical": r"\breckless\w*|\bwasteful\b|\bso-called\b|\bspending spree\b|\brepeal\w*|\brescind\w*|\bclaw(?:s|ed|ing)? ?back\b|\binflationary\b|\bradical\b|\bsocialist\b|\bunspent\b|\bfraud\w*|\bslush\b|\bboondoggle\b|\bpartisan\b|\bcuts? to\b|\bcut(?:s|ting)? (?:medicaid|snap|funding|health)|\bdevastat\w+|\bcruel\b|\bharm(?:s|ed|ful|ing)?\b|\bdisastrous\b|\bgut(?:s|ted|ting)\b|\bblock(?:s|ed|ing)?\b|\bfroze(?:n)?\b|\bfreez(?:e|ing)\b|\bwithh(?:eld|old\w*)\b|\bterminat\w+|\bcancel\w*|\btax (?:hike|increase)s?\b|\bfailed\b",
    "critical_scope": "the linking sentence itself",
    "disclosed_no": r"\b(?:voted (?:against|no)|vote against|opposed|did not (?:support|vote for)|didn.t (?:support|vote for))\b",
    "own_request": r"community project funding|community projects? (?:request|fund)|congressionally.directed spending|\bearmark\w*|\b(?:i|he|she|they|we|congress(?:man|woman)|rep(?:resentative)?\.?|senator|sen\.?)(?: \w+){0,2} (?:requested|submitted (?:a |the )?request)|member.directed|at (?:my|his|her|their) request|i (?:personally )?(?:requested|fought to include)",
    "availability": r"notice of funding opportunit\w+|\bnofo\b|applications? (?:are|is|will be) (?:now )?(?:open|due|accepted|available)|(?:accepting|submit) applications|deadline to apply|eligible (?:entities|applicants|organizations) (?:can|may) apply|how to apply|now open for applications|encourag\w+ [^.]{0,60} to apply",
    "other_source": r"annual appropriations|regular appropriations|cares act|coronavirus aid,? relief|airport improvement program|older americans act|land and water conservation fund",
}

REG = {
    "schema_version": 1, "kind": "search-s5.1-registration", "revision": 1,
    "protocol": "docs/41-S5.1-VOTE-NO-PROTOCOL.md",
    "law_rule": "Public laws enacted 2013-01-03..2026-09-30 that provide or reauthorize money awarded outside the federal government, whose final text passed by recorded vote in at least one chamber with 20 or more Nays in total. Continuing resolutions are in only if full-year or carrying a named disaster or emergency supplemental.",
    "laws": LAWS, "rules": RULES,
    "parameters": {
        "corpus_end": "2026-12-24", "primary_date_source": "scraper", "primary_enacted_from": "2021-01-03",
        "lead_sentences_chars": 600, "placebo_days": 365, "placebo_max_ratio": 0.20,
        "gate_min_members_per_party": 30, "read_sample_per_party": 50, "read_seed": "s5.1-read",
        "dev_seed": "s5.1-dev", "dev_n": 80, "max_error_publish": 0.10, "max_error_rebuild": 0.30,
        "within_law_min_no_voters": 20},
}

if __name__ == "__main__":
    p = ROOT / "data/reference/search/s5_1-registration.json"
    p.write_text(json.dumps(REG, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(p, len(LAWS))
