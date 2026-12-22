"""Audit B: which printed number is checked against which recomputed value.

Every token in docs/audit-2026-12-22/b/numbers.json (built by extract_numbers.py) ends in
exactly one bucket, decided in this order by run_all.py:
  1. FIG[id]        a figure with a recomputed value: matches or differs
  2. NONFIG[id]     not a measured figure: a unit, parameter, label, axis tick, date part,
                    version string or citation (reason given)
  3. kind != figure a date, ordinal, citation date or spelled-out cardinal (extractor kind)
  4. CANT rules     a figure that cannot be recomputed (reason given), first matching rule
  5. otherwise      UNCLASSIFIED, which run_all.py treats as an error
FIG entries: (script, key or list of keys to sum, options). Options:
  tol=x      absolute tolerance, used for resampling statistics instead of the rounding rule
  approx=1   the essay says "about"; matches when the value rounds to the printed integer
  rate=1     a ratio printed as an integer; matches when it rounds to it
  basis=...  "registration" when the check is against the registration file, "day-records"
             when the stated source is the committed day records, not the monthly files
Matching rule otherwise: counts exact; a printed decimal matches when the recomputed value
rounds to it at the printed number of decimals (half-up or half-even both accepted, so
|value - printed| <= half a unit in the last printed place).
"""
from __future__ import annotations

FIG: dict[str, tuple] = {}
NONFIG: dict[str, str] = {}


def f(essay, field, n, script, key, **opt):
    FIG[f"{essay}|{field}|{n}"] = (script, key, opt)


def nf(essay, field, ns, reason):
    for n in ns:
        NONFIG[f"{essay}|{field}|{n}"] = reason


# ------------------------------------------------------------------ friday-night-dump (S4.4)
E, S = "friday-night-dump", "friday"
BOOT = 0.02  # tolerance for bootstrap interval ends and placebo-set extremes (resampling noise)
for fld, n in (("dek", 1), ("body[4]", 1), ("provenance.denominator", 1)):
    f(E, fld, n, S, "denominator.all_party")
f(E, "body[4]", 10, S, "pre2013.releases")
f(E, "body[4]", 11, S, "pre2013.max_offices_any_year")
for n, k in ((3, "A.core.ratio"), (4, "A.core.fri_hits"), (5, "A.core.fri_releases"),
             (6, "A.core.fri_per100"), (8, "A.core.monthu_per100"), (12, "B.core.ratio"),
             (13, "B.core.fri_hits"), (14, "B.core.fri_releases"), (15, "B.core.fri_per100"),
             (17, "B.core.monthu_per100")):
    f(E, "body[6]", n, S, k)
f(E, "body[6]", 18, S, "reg.gate", basis="registration")
for fld in ("body[2]",):
    f(E, fld, 1, S, "reg.gate", basis="registration")
    f(E, fld, 2, S, "reg.gate", basis="registration")
f(E, "body[3]", 1, S, "reg.core_forms", basis="registration")
f(E, "body[10]", 9, S, "reg.core_forms", basis="registration")
f(E, "body[19]", 1, S, "reg.core_forms", basis="registration")
f(E, "body[19]", 2, S, "reg.gate", basis="registration")
f(E, "body[20]", 1, S, "reg.recon_probe_forms", basis="registration")
f(E, "body[7]", 10, S, "reg.gate", basis="registration")
f(E, "body[7]", 11, S, "reg.power_floor_hits", basis="registration")
f(E, "body[9]", 6, S, "reg.gate", basis="registration")
for fld in ("figures[0].alt",):
    f(E, fld, 3, S, "reg.gate", basis="registration")
    f(E, fld, 8, S, "reg.gate", basis="registration")
f(E, "body[7]", 5, S, "A.core.ci_lo", tol=BOOT)
f(E, "body[7]", 6, S, "A.core.ci_hi", tol=BOOT)
f(E, "body[7]", 8, S, "B.core.ci_lo", tol=BOOT)
f(E, "body[7]", 9, S, "B.core.ci_hi", tol=BOOT)
f(E, "body[7]", 13, S, "B.core.fri_hits")
f(E, "body[7]", 14, S, "B.broad.fri_hits")
f(E, "body[7]", 15, S, "B.broad.ratio")
f(E, "body[7]", 16, S, "B.broad.ci_lo", tol=BOOT)
f(E, "body[7]", 17, S, "B.broad.ci_hi", tol=BOOT)
f(E, "body[9]", 1, S, "A.pos.ratio")
f(E, "body[9]", 4, S, "B.pos.ratio")
f(E, "body[9]", 7, S, "A.plac.ratio")
f(E, "body[9]", 8, S, "B.plac.ratio")
for n, k in ((2, "A.core.per1k_words.ratio"), (3, "B.core.per1k_words.ratio"),
             (4, "dup.rows_removed"), (5, "A.core.dedup.ratio"), (6, "B.core.dedup.ratio"),
             (7, "A.core.office_day.ratio"), (8, "B.core.office_day.ratio"),
             (12, "A.core.loo.min"), (13, "A.core.loo.max"), (15, "B.core.loo.min"),
             (16, "B.core.loo.max"), (18, "A.holiday.ratio"), (22, "A.holiday.eve_per100")):
    f(E, "body[10]", n, S, k)
f(E, "body[10]", 17, S, ["max_party_ratio"])  # computed in run_all from the four party keys
f(E, "body[10]", 24, S, "A.holiday.placebo_min_per100", tol=BOOT)
f(E, "body[10]", 25, S, "A.holiday.placebo_max_per100", tol=BOOT)
f(E, "body[10]", 26, S, "A.holiday.placebo_share_beating_pct", tol=2.0)
f(E, "body[11]", 1, S, "A.other_lane_rows")  # scraped = scraper + page_html
f(E, "body[11]", 4, S, "A.lane_legacy.core.ratio")
f(E, "body[11]", 5, S, "A.lane_legacy.core.ci_lo", tol=BOOT)
f(E, "body[11]", 6, S, "A.lane_legacy.core.ci_hi", tol=BOOT)
f(E, "body[11]", 8, S, "B.lane_scraped.core.ratio")
f(E, "body[11]", 9, S, "B.lane_scraped.core.ci_lo", tol=BOOT)
f(E, "body[11]", 10, S, "B.lane_scraped.core.ci_hi", tol=BOOT)
f(E, "body[11]", 11, S, "A.lane_legacy.pos.ratio")
f(E, "body[11]", 12, S, "B.lane_scraped.pos.ratio")
f(E, "body[17]", 6, S, "A.core.len_quartile.min")
f(E, "body[17]", 7, S, "A.core.len_quartile.max")
for fld, ns in (("figures[0].alt", (1, 2, 4, 5, 6, 7)),):
    for n, k in zip(ns, ("A.core.ratio", "B.core.ratio", "A.plac.ratio", "B.plac.ratio",
                         "A.pos.ratio", "B.pos.ratio")):
        f(E, fld, n, S, k)
E2 = "svg:friday-dump-ratios"
for fld, n, k in (("text[12]", 1, "A.core.ratio"), ("text[14]", 1, "B.core.ratio"),
                  ("text[17]", 1, "A.plac.ratio"), ("text[19]", 1, "B.plac.ratio"),
                  ("text[22]", 1, "A.pos.ratio"), ("text[24]", 1, "B.pos.ratio"),
                  ("text[25]", 1, "denominator.all_party")):
    f(E2, fld, n, S, k)
f(E2, "text[12]", 3, S, "A.core.ci_lo", tol=BOOT)
f(E2, "text[12]", 4, S, "A.core.ci_hi", tol=BOOT)
f(E2, "text[14]", 3, S, "B.core.ci_lo", tol=BOOT)
f(E2, "text[14]", 4, S, "B.core.ci_hi", tol=BOOT)
nf(E, "body[6]", (7, 9, 16), "unit ('per 100 releases')")
nf(E, "body[10]", (1, 23), "unit ('per 1,000 words', 'per 100 releases')")
nf(E, "body[10]", (21,), "parameter: number of placebo date sets")
nf(E, "body[7]", (1, 2), "parameter: bootstrap resamples and interval level")
nf(E, "body[17]", (3,), "reference value (ratio 1.0 = no Friday effect)")
nf(E, "body[19]", (4,), "name of a hash function (SHA-256)")
nf(E, "figures[0].caption", (6,), "parameter: interval level")
nf(E, "provenance.estimator", (1, 2), "parameter: interval level and bootstrap resamples")
nf(E, "provenance.denominator", (2,), "parameter: minimum statement length (20 words)")
nf(E2, "text[8]", (1,), "reference line label (1.0)")
nf(E2, "text[9]", (1,), "threshold line label (1.5, the registered gate)")
nf(E2, "text[12]", (2,), "parameter: interval level")
nf(E2, "text[14]", (2,), "parameter: interval level")
nf(E2, "text[26]", (1,), "parameter: interval level")

# ------------------------------------------------------------------ president-naming (S2.9)
E, S = "president-naming", "president"
f(E, "body[3]", 11, S, "total.releases")
f(E, "body[3]", 12, S, "total.words")
f(E, "provenance.window", 9, S, "total.releases")
f(E, "provenance.window", 10, S, "total.words")
for fld, ns in (("body[4]", (1,)), ("body[15]", (3,)), ("body[15]", (8,)),
                ("figures[0].caption", (2,))):
    pass
f(E, "body[4]", 1, S, "years_out_higher")
f(E, "body[4]", 3, S, "ratio.min")
f(E, "body[4]", 5, S, "ratio.max")
f(E, "body[4]", 7, S, "ratio.median")
f(E, "figures[0].caption", 2, S, "years_out_higher")
f(E, "figures[0].caption", 4, S, "ratio.min")
f(E, "figures[0].caption", 6, S, "ratio.max")
for n, k in ((2, "2013.rate.R.out"), (4, "2013.releases.R"), (5, "2013.rate.D.in"),
             (6, "2013.releases.D"), (8, "2017.rate.D.out"), (9, "2017.releases.D"),
             (10, "2017.rate.R.in"), (11, "2017.releases.R"), (13, "2022.rate.R.out"),
             (14, "2022.releases.R"), (15, "2022.rate.D.in"), (16, "2022.releases.D"),
             (18, "2025.rate.D.out"), (19, "2025.releases.D"), (20, "2025.rate.R.in"),
             (21, "2025.releases.R")):
    f(E, "body[5]", n, S, k)
for n, k in ((13, "2020.ratio"), (15, "2019.ratio"), (17, "2023.ratio"), (19, "2024.ratio")):
    f(E, "body[9]", n, S, k)
f(E, "body[15]", 1, S, "total.possessive_straight")
f(E, "body[15]", 2, S, "total.mentions")
f(E, "body[15]", 3, S, "poss.years_out_higher")
f(E, "body[15]", 5, S, "poss.ratio.min")
f(E, "body[15]", 6, S, "poss.ratio.max")
f(E, "body[15]", 7, S, "total.news_pages")
f(E, "body[15]", 8, S, "nonews.years_out_higher")
f(E, "body[15]", 10, S, "nonews.ratio.min")
f(E, "body[15]", 11, S, "nonews.ratio.max")
f(E, "body[15]", 15, S, "scraper_pre2021.min_releases")
f(E, "body[15]", 16, S, "scraper_pre2021.max_releases")
f(E, "body[15]", 17, S, "scraper_pre2021.years_agree")
nf(E, "dek", (1,), "span of the series in years (2013-2026), a window, not a measurement")
nf(E, "body[0]", (1,), "span of the series in years, a window")
nf(E, "body[4]", (2,), "denominator of '14 of 14' = years in the window")
nf(E, "body[15]", (4, 9, 18), "denominator = years in the window")
nf(E, "figures[0].caption", (3,), "denominator = years in the window")
nf(E, "body[14]", (2,), "span in years, a window")
for fld, ns in (("body[3]", (10,)), ("body[5]", (3,)), ("figures[0].alt", (1,)),
                ("figures[0].caption", (1,)), ("provenance.estimator", (1,))):
    nf(E, fld, ns, "unit ('per 1,000 words')")
nf(E, "provenance.estimator", (3,), "parameter: minimum statement length (20 words)")
nf(E, "provenance.window", (3, 4), "Congress numbers (labels)")
nf(E, "provenance.receipts method", (1, 2), "receipt-selection parameter / HTTP status code")

# ------------------------------------------------------------------ provenance-seam
E, S = "provenance-seam", "seam"
for fld, n, k in (("body[2]", 1, "mirror.files"), ("provenance.seam evidence", 1, "mirror.files"),
                  ("body[2]", 4, "lane.legacy.records"), ("body[2]", 5, "lane.scraper.records"),
                  ("body[2]", 6, "lane.page_html.records"), ("body[3]", 3, "legacy.2020-12.records"),
                  ("body[3]", 4, "legacy.2020-12.offices"), ("body[3]", 6, "legacy.2021-01-01..03.records"),
                  ("body[3]", 9, "all.2020-12.offices"), ("body[3]", 11, "all.2021-01.offices"),
                  ("body[3]", 13, "all.2021-02.offices"), ("body[5]", 4, "2020.D.records"),
                  ("body[5]", 5, "2021.D.records"), ("body[5]", 6, "2020.D.records_per_office"),
                  ("body[5]", 7, "2021.D.records_per_office"), ("body[5]", 8, "2020.D.offices"),
                  ("body[5]", 9, "2021.D.offices"), ("body[5]", 10, "2020.R.records"),
                  ("body[5]", 11, "2021.R.records"), ("body[5]", 12, "2020.R.records_per_office"),
                  ("body[5]", 13, "2021.R.records_per_office"), ("body[5]", 14, "2020.R.offices"),
                  ("body[5]", 15, "2021.R.offices"), ("body[7]", 3, "share_D_1320.legacy_pct"),
                  ("body[7]", 4, "share_D_1320.scraper_pct"), ("body[7]", 5, "share_D_1320.gap_points"),
                  ("receipts[10].note", 1, "share_D_1320.gap_points"),
                  ("body[13]", 2, "c117.scraped_share_pct"), ("receipts[14].note", 1, "c117.scraped_share_pct"),
                  ("body[13]", 3, "c117.legacy_records"),
                  ("figures[0].caption", 3, "legacy.2020-12.records"),
                  ("figures[0].caption", 5, "legacy.2021-01-01..03.records")):
    f(E, fld, n, S, k, **({"rate": 1} if k.endswith("records_per_office") else {}))
for fld in ("body[6]", "receipts[8].note"):
    n0 = 2 if fld == "body[6]" else 1
    f(E, fld, n0, S, "halfA.legacy_share_pct", approx=1)
    f(E, fld, n0 + 1, S, "halfB.scraped_share_pct", approx=1)
E2 = "svg:p8-seam-lanes"
f(E2, "text[15]", 1, S, "mirror.files")
f(E2, "text[15]", 2, S, "page_html.monthly_max_2017_2022")
f(E2, "text[16]", 1, S, "all.2020-12.offices")
f(E2, "text[16]", 3, S, "all.2021-01.offices")
f(E2, "text[16]", 5, S, "all.2021-02.offices")
nf(E, "body[13]", (1,), "Congress number (label)")
nf(E, "provenance.window", (2, 4), "date part (month of 2001-01 / 2026-07)")
nf(E, "provenance.rerun, shard lanes", (1,), "environment setting in a command (PYTHONHASHSEED=0)")
nf(E, "receipts[20].note", (1, 2), "identifier (S1.6 / propublica[6] index)")
for fld in ("receipts[21].member", "receipts[28].member", "receipts[29].member"):
    nf(E, fld, (1,), "identifier in a citation title (session / correction / erratum number)")
nf(E2, "text[14]", (2, 4), "date part (month)")
E3 = "svg:p8-verdict-table"
f(E3, "text[10]", 1, S, "c117.legacy_records")
nf(E3, "text[31]", (1,), "parameter: window length (90 days)")
nf("svg:s29-president-naming", "text[12]", (1,), "unit ('per 1,000 words')")

# ------------------------------------------------------------------ great-intensification
E, S = "great-intensification", "great"
f(E, "body[15]", 1, S, "coverage.2013.records")
f(E, "body[15]", 3, S, "coverage.2020.records")
f(E, "body[15]", 5, S, "coverage.2013.per_day")
f(E, "body[15]", 6, S, "coverage.2020.per_day")
f(E, "body[15]", 7, S, "coverage.2013.members")
f(E, "body[15]", 9, S, "coverage.2020.members")
for fld, n_ign, n_cnt, ph in (("body[19]", 3, 4, "the_employer_mandate"),
                              ("body[20]", 4, 5, "50th_anniversary_of_the_march_on"),
                              ("body[21]", 4, 5, "an_additional_13_weeks_of"),
                              ("body[22]", 3, 4, "nomination_of_judge")):
    f(E, fld, n_ign, S, f"receipt.{ph}.ignition_days")
    f(E, fld, n_cnt, S, f"receipt.{ph}.peak_offices")
f(E, "body[19]", 5, S, "receipt.the_employer_mandate.lifespan_days")
for i in range(12):
    ph = ("the_employer_mandate" if i < 3 else "50th_anniversary_of_the_march_on" if i < 6
          else "an_additional_13_weeks_of" if i < 9 else "nomination_of_judge")
    n = 3 if i in (0, 1, 2, 9, 10, 11) else 4
    f(E, f"receipts[{i}].note", n, S, f"receipt.{ph}.ignition_days")
nf(E, "body[2]", (1, 2), "parameter: burst bar (15 offices) and gap (14 days)")
nf(E, "body[15]", (11,), "parameter: burst bar (15 offices)")
nf(E, "body[6]", (8,), "parameter: registered bar (30 percent)")
nf(E, "body[21]", (1,), "part of a quoted phrase ('an additional 13 weeks of')")
for i in (6, 7, 8):
    nf(E, f"receipts[{i}].note", (1,), "part of a quoted phrase ('an additional 13 weeks of')")
nf(E, "provenance.estimator", (1, 2, 3, 4, 5), "parameter of the estimator or gate")
nf(E, "provenance.window", (4, 6, 7), "date part / document section number")
nf(E, "provenance.finding", (1,), "session number (label)")
nf(E, "provenance.registration scope", (1, 3), "document section / line number")
nf(E, "provenance.receipts method", (1, 3), "selection rule restating the printed medians (34 d, 3 d)")

# ------------------------------------------------------------------ self-audit (S1.9)
E, S = "self-audit", "self"
f(E, "body[15]", 3, S, "18_to_21_years_old.max_week_offices")
f(E, "body[16]", 1, S, "gun_trafficking_and_straw_purchases.max_week_offices")
f(E, "body[17]", 1, S, "paid_family_and_medical_leave.max_week_offices")
f(E, "body[18]", 1, S, "the_price_of_prescription_drugs.max_week_offices")
E2 = "svg:race-2026-w23"
for fld, k in (("text[3]", "race.2022-W23.18_to_21_years_old.D"),
               ("text[5]", "race.2022-W23.down_on_gun_trafficking_and.D"),
               ("text[7]", "race.2022-W23.out_of_the_hands_of.D"),
               ("text[9]", "race.2022-W23.to_be_signed_into_law.D")):
    f(E2, fld, 1, S, k)
nf(E2, "text[0]", (1,), "Congress number (label)")
nf(E2, "text[2]", (1, 2), "part of a quoted phrase ('18 to 21 years old')")
for fld in ("body[3]", "body[14]", "figures[1].alt", "figures[1].caption", "provenance.window",
            "provenance.receipts method"):
    nf(E, fld, (1,), "Congress number or index label (117)")
nf(E, "body[15]", (1, 2), "part of a quoted phrase ('18 to 21 years old')")
for i in (1, 2, 3):
    nf(E, f"receipts[{i}].note", (1, 2), "part of a quoted phrase ('18 to 21 years old')")
nf(E, "body[4]", (4,), "parameter: member cap (40)")
nf(E, "provenance.estimator", (1,), "parameter: member cap (40)")
nf(E, "body[14]", (2,), "parameter: receipt bar (30 offices)")
nf(E, "provenance.receipts method", (1,), "parameter: receipt bar (30 offices)")
nf(E, "provenance.receipts method", (2,), "index label (117)")
nf("svg:s19-weekly-overlap", "text[15]", (1,), "n-gram length label (five-gram)")
nf("svg:s19-weekly-overlap", "text[16]", (1,), "Congress number (label)")

# ------------------------------------------------------------------ graveyard-2026
E, S = "graveyard-2026", "graveyard"
f(E, "body[9]", 12, S, "s110a.valid_years")
f(E, "body[9]", 11, S, ["s110a.need"])  # ceil(0.9 n), computed in run_all
f(E, "body[9]", 13, S, "s110a.years_support")
f(E, "body[9]", 14, S, "s110a.autumn_below_summer")
f(E, "body[9]", 15, S, "s110a.autumn_below_spring")
f(E, "receipts[12].note", 2, S, "s110a.years_support")
f(E, "receipts[12].note", 3, S, "s110a.valid_years")
f(E, "receipts[12].note", 4, S, ["s110a.need"])
nf(E, "body[5]", (1, 2, 21), "parameter: phrase bar (20 offices) and registered gate (3x)")
nf(E, "body[6]", (1, 2, 20), "parameter: cell floor (100 members) and size bar (0.20)")
nf(E, "body[9]", (1,), "parameter: window length (90 days)")
nf(E, "body[13]", (1,), "parameter: cap (60 days)")
nf(E, "receipts[11].note", (1, 2), "document section / line number")
nf(E, "provenance.editorial order", (1,), "document section number")
for fld in ("provenance.rerun, S1.12", "provenance.rerun, S3.7", "provenance.rerun, S1.1 S1.3 S1.8",
            "provenance.rerun, HX.5"):
    nf(E, fld, (1,), "environment setting in a command (PYTHONHASHSEED=0)")

# ------------------------------------------------------------------ retrospective-2026
E, S = "retrospective-2026", "retro"
DR = {"basis": "day-records"}
f(E, "body[2]", 2, S, "freeze.day_records", **DR)
f(E, "provenance.symmetry audits", 1, S, "freeze.day_records", **DR)
f(E, "body[10]", 3, S, ["stmts.2026-11-03.D", "stmts.2026-11-03.R"], **DR)
for fld, nd, nr in (("body[10]", 4, 5), ("figures[0].caption", 4, 5), ("receipts[0].note", 1, 2)):
    f(E, fld, nd, S, "stmts.2026-11-03.D", **DR)
    f(E, fld, nr, S, "stmts.2026-11-03.R", **DR)
for n, k in ((3, "stmts.2026-10-12..2026-10-16.D"), (4, "stmts.2026-10-12..2026-10-16.R"),
             (7, "stmts.2026-10-19..2026-10-23.D"), (8, "stmts.2026-10-19..2026-10-23.R"),
             (11, "stmts.2026-10-26..2026-10-30.D"), (12, "stmts.2026-10-26..2026-10-30.R"),
             (15, "stmts.2026-11-02..2026-11-06.D"), (16, "stmts.2026-11-02..2026-11-06.R")):
    f(E, "body[14]", n, S, k, **DR)
f(E, "body[16]", 3, S, "stmts.2026-11-04..2026-11-06.D", **DR)
f(E, "body[16]", 4, S, "stmts.2026-11-04..2026-11-06.R", **DR)
f(E, "body[16]", 6, S, "stmts.2026-11-04.R", **DR)
f(E, "body[16]", 7, S, "offices.2026-11-04.R", **DR)
f(E, "body[19]", 4, S, "phrases.2026-11-04..10.distinct", **DR)
f(E, "receipts[32].note", 1, S, "stmts.2026-11-04.D", **DR)
f(E, "receipts[32].note", 2, S, "stmts.2026-11-04.R", **DR)
nf(E, "body[5]", (2,), "software version (Ubuntu 26.04)")
nf(E, "receipts[31].member", (1,), "software version (Ubuntu 24.04)")
nf(E, "body[10]", (1, 2), "parameter (40 percent readiness ratio) / lane label (Lane-1)")
for fld, ns in (("body[13]", (1,)), ("figures[0].alt", (1,)), ("figures[0].caption", (1,)),
                ("receipts[0].note", (3,)), ("provenance.day records", (3, 4)),
                ("provenance.readiness replay", (1,)), ("provenance.estimators", (1,))):
    nf(E, fld, ns, "lane label (Lane 1)")
nf(E, "body[14]", (2, 6, 10, 14), "date part (day of month closing a date range)")
nf(E, "body[16]", (2,), "date part (day of month closing a date range)")
nf(E, "body[17]", (2, 4, 5), "date part (day of month)")
nf(E, "body[19]", (6, 11), "date part (day of month)")
nf(E, "body[18]", (3,), "phrase unit count, see CANT (receipt picks)")  # overwritten below
del NONFIG[f"{E}|body[18]|3"]
nf(E, "receipts[30].note", (1, 2, 4, 5), "clock time (HH:MM UTC)")
nf(E, "receipts[33].member", (1,), "identifier in a citation title")
nf(E, "provenance.outage", (3, 4), "session number (label)")
nf(E, "provenance.readiness replay", (2, 3), "parameter (READY_RATIO, MAX_WAIT_DAYS)")
nf(E, "provenance.estimators", (2, 3, 4), "parameter (phrase floor 3 offices, 10 phrases kept)")
nf(E, "provenance.window", (4, 5, 7, 8), "date part (MM-DD)")
nf(E, "provenance.phrase receipts", (2,), "parameter (unit floor 3)")
nf("svg:p7-daily-statements", "text[17]", (1,), "lane label (Lane 1)")

# ------------------------------------------------------------------ cannot recompute
LOST = "the per-lane phrase shards and the phrase ledger were lost with the 2026-11-30 drive failure"
CANT_ID: dict[str, str] = {
    "graveyard-2026|body[6]|21": "Senate offices in the legacy lane 2013-2016: the mirror's member.chamber "
    "field is not reliable (audit B checker found a House member's record labelled Senate; the field "
    "gives 1 office, a lookup on any record gives 247); the S3.7 count used the date-effective roster, "
    "which is not on disk",
}
CANT: list[tuple[str, str, str]] = [
    # (essay, field regex, reason)
    ("friday-night-dump", r".*", "UNMAPPED"),
    ("president-naming", r"body\[14\]",
     "Congressional Record Extensions of Remarks lane (CREC): not among the monthly press files; "
     "the CREC lane was lost on 2026-11-30"),
    ("president-naming", r"body\[9\]",
     "House majority by year: a reference-table fact, not a corpus figure (data/reference/search/"
     "chambers-control.json); not recomputed from monthly files"),
    ("provenance-seam", r"body\[13\]", "S1.9 five-gram overlap (matched-member draw and content filter "
     "defined only in code); " + LOST),
    ("provenance-seam", r"body\[17\]", "verdict statistics copied from the search ledger (S1.6, S2.3, "
     "S1.10); " + LOST),
    ("provenance-seam", r".*", "verdict statistic copied from the search ledger; " + LOST),
    ("svg:p8-verdict-table", r".*", "verdict table copied from the search ledger; " + LOST),
    ("great-intensification", r".*", "median over every burst of every phrase in the propublica-lane "
     "shards (phrase definition, family merge and unit key with the member roster are code-only); " + LOST),
    ("svg:great-intensification-lanes", r".*", "burst medians per year; " + LOST),
    ("self-audit", r".*", "S1.9 weekly five-gram overlap (matched-member draw capped at 40, content "
     "five-gram filter and co-sign rule defined only in code); " + LOST),
    ("svg:s19-weekly-overlap", r".*", "S1.9 weekly overlap series; " + LOST),
    ("svg:race-2026-w23", r".*", "bar for a five-gram that overlaps an office or bill name: the docs/19 "
     "name-span strip index used for the race was not recovered"),
    ("graveyard-2026", r"body\[5\]", "S1.12 leadership-origin statistic: needs the leadership-title "
     "table and the per-Congress phrase shards; " + LOST),
    ("graveyard-2026", r"body\[6\]", "S3.7: needs the margin-of-victory table and each member's "
     "on-script index (built from the phrase ledger); " + LOST),
    ("graveyard-2026", r"body\[9\]", "S1.10 election-window and placebo-year geometry is defined only "
     "in code (wave_s1); not reimplemented"),
    ("graveyard-2026", r"body\[10\]", "S4.2 blame-unit classification is defined only in code; "
     "not reimplemented"),
    ("graveyard-2026", r"body\[11\]", "HX.5 reuse share over four- to six-gram phrase sets; " + LOST),
    ("graveyard-2026", r"body\[13\]", "S1.1/S1.3 per-Congress phrase ledger statistics; " + LOST),
    ("graveyard-2026", r".*", "verdict statistic copied from the search ledger; " + LOST),
    ("retrospective-2026", r"body\[5\]", "GitHub Actions run list: not a corpus figure; not "
     "recomputed by audit B (reproducible with gh run list for 2026-10-28..11-11)"),
    ("retrospective-2026", r"body\[10\]", "readiness replay over gate-time Lane-1 counts recorded in the "
     "assembly manifests; not recomputed by audit B"),
    ("retrospective-2026", r"body\[(7|8|23)\]|figures|receipts\[33\]", "count of repaired days / manifests "
     "(assembly manifests and corrections log); not recomputed by audit B"),
    ("retrospective-2026", r"body\[(17|18|19)\]", "phrase-evidence receipts (data/derived/phrase-evidence."
     "json): the phrase evidence file is audit A's subject; not recomputed by audit B"),
    ("retrospective-2026", r".*", "not recomputed by audit B"),
    ("svg:p7-daily-statements", r".*", "axis or label of the daily-statements chart"),
    ("svg:s29-president-naming", r".*", "UNMAPPED"),
    ("svg:friday-dump-ratios", r".*", "UNMAPPED"),
    ("svg:p8-seam-lanes", r".*", "UNMAPPED"),
]
