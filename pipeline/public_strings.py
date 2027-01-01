"""Canonical public product language.

Public promises and labels live here so a wording review has one code surface. Renderers may
add page-specific facts, but they do not restate or expand these promises.
"""
from __future__ import annotations

import os

from . import config


PRODUCT_PROMISE = (
    "OnScript measures repeated language in the congressional press releases it observes. "
    "It renders each party's observed day as a cited automated composite."
)

TAGLINE = "Observed congressional language, rendered as two cited automated composites."

DEFAULT_DESCRIPTION = (
    "OnScript measures repeated language in observed congressional press releases and publishes "
    "cited automated composites."
)

OG_IMAGE_ALT = "OnScript automated measurement of observed congressional language."

AUTOMATED_MEASUREMENT_LABEL = (
    "Automated measurement. Composite prose is generated from claims selected and counted by code."
)

POST_MEASUREMENT_LABEL = "automated measurement and composite"

SYMMETRY_PROMISE = (
    "Both parties use the same pipeline, prompts, thresholds, and publication checks. "
    "The nightly audit publishes the shared fingerprints."
)

CITATION_PROMISE = (
    "Since December 24, 2026, every distilled claim links to at least three source publications from at least "
    "three different offices. Some earlier claims fall short, and their day pages say so."
)

DAY_CITATION_NOTE = "Every distilled claim above is citation-backed."
DAY_CITATION_SHORT_NOTE = "A claim above falls short of today's three-office rule; the note beside it says how."

# Finding 13 of the 2026-12-25 review. Published days are not rewritten, so the page says what is missing.
CLAIM_TWO_OFFICES_NOTE = (
    "This claim comes from {offices} offices. The count in the line above also counted a joint release as a "
    "separate source. Since December 24, 2026 a claim needs three different offices."
)
CLAIM_NO_LINKS_NOTE = "No source link was stored for this claim. Since December 24, 2026 a claim needs three."

# Finding 2 of the same review (phrase ledger v5).
CAPITALISED_USES_NOTE = (
    "Two or more capitalized words in a row may be a private person's name. A phrase is listed for a party "
    "on a day only when at least three independent sources in that party used it where it cannot be part of "
    "such a name. Once it is listed, every use is counted, capitalized or not. On phrase pages a "
    "phrase typed with a straight apostrophe and the same phrase typed with a curly one are still counted "
    "apart, so a few peaks are too low. Uses that touch a name we "
    "withhold are never counted. The test for stock wording, a phrase in more than 5% of one party's "
    "releases in a Congress, counts only the uses that cannot be a name."
)

# A name judged by the day (build.attach_day_names).
NAMED_THAT_DAY_NOTE = (
    "A party's most synchronized phrase is never an official name, such as a bill's title or a committee. A "
    "phrase counts as a name when at least 80% of the releases that use it use it only inside one, measured "
    "over the whole Congress and again over that day's releases from both parties. A name stays in the tables "
    "with its count."
)

ABOUT_DESCRIPTION = "A symmetric, citation-backed measurement of observed congressional language."

# docs/39 M3, Constitution Article XVII. The homepage note used to say the composite phrasing was
# "a placeholder until the live model voice is wired in" while the same page showed the other
# party's line generated and verified by the model. The instrument may not misdescribe itself.
# S74-15 P4b: the note used to assert one cause ("verified claims cannot support a model-written
# composite") for every deterministic line, including lines whose model text was rejected for a style
# word. It now states the rule true of every case; each day's own reason follows it on the page.
HOMEPAGE_HONESTY_NOTE = (
    "Honesty note: a party's line is composed deterministically from the day's measured statistics "
    "whenever the model voice is not called or its text fails a publication check. The numbers, "
    "quotes, and receipts are always real and verified; only the connective phrasing differs. "
    "Each line states its own generator and reason, so the two parties can differ on the same day."
)

# docs/39 M2. The methodology described Lane 2 in the present tense while the corpus is entirely
# Lane 1. That is the good outcome for symmetry and it deserves saying plainly.
LANE_TWO_POPULATION_NOTE = (
    "Lane 2 is not currently populated: every citation on this site today is Lane 1, a press "
    "release from an official office."
)

# docs/39 §6, S67-1. THE FRONT DOOR. Everything else on the homepage assumes the reader already
# knows what this is; a stranger arriving from a shared link got a temporal-state banner and a
# participation table before any sentence told them what they were looking at. Plain words on
# purpose: no lane, no unit key, no composite, no denominator.
FRONT_DOOR = (
    "OnScript reads what members of Congress publish and counts the phrases they say together. "
    "Every claim below links to the press releases it came from."
)

# S67-1. The method blocks that used to sit above the composites now sit inside collapsed
# disclosures. Each summary says, in reader words, what opening it will show.
DISCLOSURE_PARTICIPATION = "How this is counted"
DISCLOSURE_CLASS_LANES = "How phrases are sorted"

# S67-1. Member counts and publication counts are different bases and sit next to each other on the
# day page. Saying so once, where they touch, is cheaper than a reader inferring that one is wrong.
DENOMINATOR_BASES_NOTE = (
    "These two bases differ. Office counts come from the day's eligible caucus offices in the "
    "nightly symmetry audit; publication counts come from the day's source publications. A joint "
    "release is one publication and can carry several offices, so the two never have to agree."
)

# S67-2b. The homepage exemplar charts pick themselves, and the rule is printed under them so a
# reader can check the pick rather than trust it. The office floor is interpolated from its owning
# constant at render time; this string carries the shape of the rule, never the number.
ADOPTION_SELECTION_RULE = (
    "How these two were chosen: for each party independently, code takes that party's phrase with "
    "the highest single-day office count in the trailing {window} days, counting only phrases that "
    "reached at least {floor} offices on some day in that window. Ties go to the earlier first "
    "appearance, then to the alphabetically first identifier. No model chooses, and neither party's "
    "pick constrains the other's."
)
ADOPTION_EMPTY_PANEL = (
    "No phrase reached the coordination floor in this window. The panel is left empty rather than "
    "lowering the bar to fill it."
)

# S67-4d. Vercel Web Analytics, enabled 2026-08-09. One same-origin script served by the host.
ANALYTICS_DISCLOSURE = (
    "Visit counting: the host counts page views in aggregate and without cookies. No identifier is "
    "set, nothing follows a reader to another site, and no data is sold or shared."
)

# S67-6. Velocity is a ranked column on the phrases index with no definition anywhere on the site.
# The wording follows pipeline/build._velocity's docstring, which owns the calculation.
VELOCITY_DEFINITION = (
    "Velocity is the day's count of independent sources for a phrase divided by the average of its counts "
    "over the previous 14 days it appeared. A phrase used as much as usual sits near 1."
)

# S67-6. Repeated-phrase tables are per-party against each caucus's own denominator, so a reader
# comparing raw row counts across the two tables is reading caucus size, not coordination.
PARTY_IMBALANCE_NOTE = (
    "Each table is one party measured against that party's own caucus, so row counts are not "
    "comparable across the two. Differences in how much each party publishes are measured in the "
    "nightly symmetry audit, not here."
)

# S67-6. The measured identity is the normalized key ("1 8 billion"); the surface form is one real
# spelling from the sources, shown so the key reads as measurement output rather than a typo.
SURFACE_FORM_LABEL = "As published"
SURFACE_FORM_NOTE = (
    "The measured identity is the normalized key above. This is one spelling of it as it appeared "
    "in the sources, chosen by frequency."
)

# S67-7a. The standing labels an essay carries, from the docs/20 publication gates and the finding
# cards that already use these exact keys. The renderer shows the label with its meaning, so a
# reader meets the caveat rather than a tag they have to decode.
ESSAY_LABELS = {
    "correlation-not-cause": "A measured association. No causal claim is made.",
    "replication": "A re-run of an earlier finding on a different instrument or window.",
    "matched-controls": "Compared groups were matched before measuring.",
    "symmetric-instrument": "Both parties passed through the same pipeline and thresholds.",
    "party-asymmetric": "The result differs by party. The method that produced it does not.",
    "descriptive": "A description of the corpus, not a test of a hypothesis.",
    "pre-registered": "The direction was recorded before the measurement ran.",
    "mention-not-hostility": "Counts how often a name appears. It does not measure tone or intent.",
    "null-not-proof-of-absence": "The test found no effect at its threshold. That does not prove there is none.",
}

ESSAY_STANDING_NOTE = (
    "Every number in this piece comes from the published record and can be recomputed from the "
    "sources it cites."
)

# S74-19. A post names the composite's state in reader words. The day page keeps the state's
# identifier beside the same fact; a post that printed "Composite state:
# withheld_no_eligible_claim" showed an internal name to the public. Keys are
# distill.COMPOSITE_STATES (tested against the live tuple) plus the render-time "corrected".
COMPOSITE_STATE_POST_TEXT = {
    "generated_verified": "Composite: model-written, checked against the day's sources.",
    "deterministic_fallback": "Composite: composed by code from the day's counts.",
    "withheld_no_eligible_claim": "No shared phrase met the publication standard, so there is no composite.",
    "withheld_verifier_failure": "Composite withheld: the text failed a publication check.",
    "corrected": "Composite: corrected after publication.",
}

# The deterministic template opened "Today N of us released statements" until 2026-12-22, where N
# counts press releases. Stored records and posted threads are not rewritten; the pages that show
# them say what the number counts.
COUNT_UNIT_CORRECTION_NOTE = (
    "Corrected on this page: as first published, this line's opening sentence gave its number of "
    "press releases as a number of members. The number has not changed. The stored day record keeps "
    "the original wording."
)
POSTED_COUNT_UNIT_NOTE = (
    "Shown as posted. The number in this thread's sentence about members releasing statements "
    "counts press releases, not members."
)

# docs/43 row 2. Phrase counts start in January 2025 and 5 in 6 tracked phrases are in older releases we hold, so
# no surface may read that first date as where a phrase began (pipeline/earlier_use.py owns the check).
FIRST_DAY_LABEL = "First day since January 2025"
EARLIER_USE_THIN_NOTE = "We hold few releases from the early years, so an earlier use can be missing here."
EARLIER_USE_NONE = "No use found in the releases we hold from 2001 through 2024."
EARLIER_USE_UNCHECKED = "Not checked against our older releases yet, so no first office is named."
FIRST_USE_LINE_NOTE = (
    "Note: this line names an office as the first recorded user of a phrase. That search looked back only to "
    "January 2025. The stored day record keeps the original wording."
)
POSTED_FIRST_USE_NOTE = (
    "Shown as posted. \"First recorded\" can mean first since January 2025 only. The phrase page says whether "
    "we hold an earlier use."
)
FIRST_USE_METHOD_NOTE = (
    "A first day on this site is the first day since January 2025, not where a phrase began. We also hold "
    "releases from 2001 through 2024. Each phrase page says how many of them, at least, use the same words "
    "and gives the earliest date we found. The early years are thin, so the number is not a trend. The search "
    "reads hyphens as spaces and needs the words in one sentence, so it can miss a use. We name a first office only when the older releases were checked and none has the phrase. New "
    "phrases wait until we run that search again, and until then their pages say they are not checked."
)

# docs/43 row 5. In a random 60 receipt links, 12 had no good capture, so the link may not say one exists.
WAYBACK_LINK_LABEL = "look up on the Wayback Machine"

# docs/43 rows 1 and 8 (pipeline/office_gaps.py computes the numbers).
OFFICE_GAPS_GENERAL = "For some offices we hold no release credited to them. Their words are missing from every count."
OFFICE_GAPS_EFFECT = (
    "Their words are missing from every count, but party totals include these offices on the days they had "
    "a member, so a share can read low. We cannot tell whether an office published nothing or our source missed it."
)
TEXT_GAPS_GENERAL = (
    "For some releases our source gave us an address and no text. They count toward no phrase and no release total."
)
TEXT_GAPS_EFFECT = (
    "These releases count toward no phrase and no release total. If the source adds the text, a later run counts it."
)
SHARED_TEXT_GENERAL = (
    "Some releases reached us with a website box, an office address or another item's text in place of their own."
)
SHARED_TEXT_EFFECT = (
    "We find only exact repeats, so there may be more. They count in release totals, and their words can count "
    "toward phrases."
)
SECOND_COPIES_GENERAL = (
    "Release totals count some releases twice, because our source lists the same release at two addresses."
)
LEADERSHIP_GAPS_GENERAL = (
    "Releases from sites run for a leadership post, such as the Speaker's, are not counted for any office or party."
)
LEADERSHIP_GAPS_EFFECT = (
    "They are not counted for any office or party, so a phrase that began on one of these sites can show a "
    "later first day here."
)

# docs/43 row 12: the document-share rule in phrases._df_share.
END_MARK_NOTE = (
    "Text after a \"###\" mark, the usual sign that a release has ended, is not counted, and this sometimes drops part "
    "of a release."
)
STOCK_PHRASE_NOTE = (
    f"A phrase that appears in more than {config.BOILERPLATE_DF_SHARE_MAX:.0%} of one party's releases in one Congress is "
    "treated as stock wording, such as \"the American people\", and left out for every party and every date. It has no "
    "count and gets no page, so a missing phrase is not an unused one. A new Congress applies this test only after "
    f"{config.BOILERPLATE_DF_MIN_CONGRESS_DOCS:,} releases in all and {config.BOILERPLATE_DF_MIN_DOCS} from the party being "
    "tested, because early in a Congress one real shared message could pass the limit by itself. The same limits "
    "apply to every party."
)

# What the public data is and what a reader can do with it. Every surface that describes the release
# (methodology, about, README, SECURITY, CITATION) says the same two things; tests/test_release_truth.py
# runs the commands behind them without the salt.
ROLLING_RELEASE_NOTE = (
    "The raw statements and the full phrase ledger are in one rolling release. Each run replaces its "
    "files and keeps no earlier or dated copy. A raw month file is the upstream mirror's copy at the "
    "latest run, so text edited or withdrawn upstream changes here too. A SHA-256 file sits beside "
    "each asset, and each run's manifest in the source repository records the upstream commit and the "
    "SHA-256 of every month file it read."
)
WITHOUT_SALT_NOTE = (
    "Without the project's private key, anyone can verify the checksums, restore the release, "
    "run the committed-subset reproduction, and count the released statements with their own code. "
    "The project's own rebuild, site render, and redaction check do not run without that key. They "
    "stop at the privacy gate, whose key is held back so the list of withheld private names cannot "
    "be recovered."
)

# The methodology's prompt section. P1's half is chosen by extract.MODEL_EXTRACTION_IN_USE.
PROMPTS_IN_USE_NOTE = (
    "P2 and P3 are the exact prompts the composite voice runs on, versioned and public."
)
P1_IN_USE_NOTE = "P1 is the exact prompt the extraction step runs on."
P1_NOT_IN_USE_NOTE = (
    "P1 is not in use. It was written for a model extraction step that has never run: the fragments "
    "and topic tags on this site are chosen by deterministic code."
)
VOICE_COST_NOTE = (
    "A day costs nothing only when the model is not called. When the model is called and its text "
    "fails a publication check, the page shows the deterministic line and the call is still paid for "
    "and counted here."
)

BETA_LABEL = "Public beta measurement instrument"
BETA_LABEL_ENV = "ONSCRIPT_BETA_LABEL_ENABLED"


def beta_label_enabled(environ: dict[str, str] | None = None) -> bool:
    """Deployment gate for the centralized beta label. Dark by default."""
    source = os.environ if environ is None else environ
    return source.get(BETA_LABEL_ENV, "").strip().lower() in {"1", "true", "yes", "on"}

OBSERVATION_SCOPE = (
    "Observed means present in the mirrored source corpus. It does not mean every eligible office "
    "published or that every office endpoint was collected successfully."
)

COVERAGE_DEPRECATION_NOTE = (
    "The legacy coverage percentage is retained for schema compatibility. Use observed publishing "
    "offices, eligible caucus offices, and source collection health as separate fields."
)

# S74-11 (F1). Shown when the dated roster snapshot cannot speak for the audited day.
ROSTER_HORIZON_NOTE = (
    "This day is past the last date the committed roster snapshot covers, so no eligible caucus "
    "count is published for it. Counts on this day are shown without a denominator."
)

# The same state, on the day page, in plain words. The stored audit gives the reason, so the line stays on a day that
# was published without totals after the member list is refreshed.
NO_PARTY_TOTALS_YET = (
    "Why there are no party totals: when this day was measured, the public list of members we use did not cover it "
    "yet. This happens at the start of a new Congress. Both parties are shown the same way."
)

# TR-120. The day page's party columns, when either party's caucus total is not available.
NO_DENOMINATOR_CLAUSE = "counts on this day are shown without a caucus denominator"

SOURCE_HEALTH_LIMIT = (
    "The mirror can attest to the files used by this run. It cannot attest to every eligible office "
    "endpoint, so endpoint completeness is not claimed."
)

TERM_LADDER = (
    ("Repeated phrase", "The same exact phrase appears in more than one publication."),
    ("Convergence", "Distinct offices use the same phrase within the measured window."),
    ("Shared-document reuse", "Multiple offices publish the same or near-identical document family."),
    ("Propagation", "A repeated phrase spreads across offices over time."),
    ("Probable upstream origin", "Evidence supports a likely first upstream source, with uncertainty shown."),
    (
        "Observable language coordination",
        "A thesis-level description for measured language patterns. It does not assert motive or a private process.",
    ),
)


LEXICAL_TABLE_DISCLAIMER = (
    "This table lists repeated phrase observations, ranked by how many independent sources "
    "used the same exact phrase, where a joint release or a shared letter counts once. It is not filtered to coordinated messages, so it can include official names, "
    "procedural formulas, and biographical phrasing, not only messages."
)


# R-74.32 (S74-20). Reader words for the verifier drop rate's two definitions. The status page puts
# the numbers beside this text; the methodology page carries the text alone. Neither may say the
# rate improved: the definition changed.
VERIFIER_DROP_DEFINITION_NOTE = (
    "How the verifier drop rate is counted. Each day the system proposes candidate claims: phrases "
    "that several offices of one party shared. A claim can be published only if at least three "
    "separate sources (offices, with a joint release counted once) used its exact phrase. Some "
    "candidates are proposed with fewer than three, so they could never be published; checking "
    "them and turning them down is how candidates are listed, not a finding that a claim was "
    "wrong. From 2026-11-30 the verifier drop rate counts only candidates that had three sources: "
    "claims the verifier dropped, divided by claims with three sources that were proposed, over "
    "the window shown (one, seven or thirty calendar days, both parties together). Candidates "
    "with fewer than three sources are still listed in each day's record and are counted "
    "separately as quorum-short candidates. Before 2026-11-30 the rate counted every candidate; "
    "that number is shown beside the new one for the same window. The change is in what is "
    "counted, not in how the verifier works, and it does not mean claims are checked any less "
    "strictly."
)


def day_tagline(day: str) -> str:
    """Public day-page scope with the measured date supplied by code."""
    return f"Observed congressional language on {day}, rendered as two cited automated composites."


# R-36.4 temporal state ladder. A published reading names its state so a stale or
# degraded reading is never labeled current. site.py renders the homepage heading
# from this authority (owning surface for the state strings).
TEMPORAL_HEADINGS = {
    "today": "Today on OnScript",
    "latest_complete": "Latest complete day",
    "latest_available": "Latest available reading",
    "publication_delayed": "Publication delayed",
    "no_current_reading": "No current reading",
}
TEMPORAL_STATES = tuple(TEMPORAL_HEADINGS)


def temporal_heading(state: str) -> str:
    """Return the ruled homepage heading for a temporal state."""
    return TEMPORAL_HEADINGS.get(state, TEMPORAL_HEADINGS["latest_available"])


def service_status_note(day: str, site: str) -> str:
    """Party-blind neutral note for an R-36.5 null-service day. Carries no composite prose."""
    return (f"Service status for {day}: this reading was force-finalized on low source volume "
            f"with no eligible claims, so the party composites are held. "
            f"Methodology and status: {site}/status/.")


# Finding 7 of the 2026-12-25 review; wording approved by Michael 2026-12-27. The page said a day's releases
# "are complete the next morning"; 274 of 306 party-days grew afterwards.
LATE_POSTING_NOTE = (
    "This reading covers the releases we held when it was made. Some offices post late, so later counts for "
    "the same day can be higher."
)

# A page whose phrase no longer meets the counting rules keeps its record, and says whose rules those were.
NO_LONGER_TRACKED_NOTE = (
    "Under our current counting rules this phrase no longer qualifies for tracking. The numbers on this page "
    "were counted under earlier rules and are kept for the record."
)

# Finding 6 of the same review; cutoff ruled by Michael the same day. Filled from config, so it cannot drift.
SHARED_LETTER_NOTE = (
    "When several offices release nearly the same letter on the same day, it counts as one source. Two "
    "releases are the same letter when at least {share:.0%} of the {words}-word runs in the shorter one also "
    "appear in the longer one. Each office still counts as an office."
)


def publication_lag_note(measured_day: str, lag_days: int) -> str:
    """Homepage note when the shown reading trails the expected latest complete day."""
    unit = "day" if lag_days == 1 else "days"
    return (f"This reading is for {measured_day}. The latest expected complete day has not "
            f"published, so publication is {lag_days} {unit} behind.")
