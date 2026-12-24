# DRAFT corrections from audit B (not published, not wired)

**DRAFT. Not part of the site, the corrections log or any feed.** Nothing here has been applied
to `content/essays`. Michael decides whether any of it becomes a correction.

Source of every value: `C:/ProgramData/miniconda3/python.exe -I scripts/audit_b/run_all.py`
(table: `RESULTS.md`, section "Figures that differ"). Recomputed from the monthly press files
with the July snapshot rule (records collected by 2026-07-10), see `HANDOFF-B.md`.

Ten printed figures differ. Grouped by sentence, with a proposed wording and how sure we are.

## 1. friday-night-dump, leave-one-form-out range (body[10], 3 figures)

- Printed: "keeps 2013 to 2020 between 0.83 and 0.88 and 2021 onward between 0.93 and 1.01".
- Recomputed (alternation rule, the registration's hit definition): half A 0.8371 to 0.8862,
  half B 0.9294 to 1.0034. Rounded: 0.84 to 0.89 and 0.93 to 1.00.
- Independent checker (own code) got the same four values. A per-form counting variant gives
  A 0.8757 to 0.9326, B 0.9336 to 1.0163, which does not reproduce the print either.
- Proposed: "between 0.84 and 0.89 and 2021 onward between 0.93 and 1.00".
- Confidence: medium. The original script is lost, so the printed range may come from a hit rule
  the registration does not spell out. The conclusion (no single form drives the result) holds.

## 2. friday-night-dump, holiday-eve ratio (body[10])

- Printed: 1.31. Recomputed: 1.2847 (80 eve days, eve rate 0.5801 per 100 statements).
  Checker matched 1.2847 exactly.
- Proposed: "showed 1.28 in 2013 to 2020".
- Confidence: medium; the holiday calendar rule (observed dates, eve = previous non-holiday
  weekday) is our reading of the registration. Conclusion unchanged (inside the placebo range).

## 3. friday-night-dump, placebo range (body[10], 2 figures)

- Printed: range 0.35 to 0.61; 6.0 percent beat it. Recomputed (500 random sets, our seed):
  0.3032 to 0.6988; 4.6 percent beat it (the share is inside our 2-point tolerance).
- These are extremes of a random draw, so they depend on the random stream, which the lost script
  fixed and the registration does not. **Recommend no correction**; disclose instead that the
  placebo extremes are not reproducible without the original script.

## 4. friday-night-dump, length-quartile range (body[17])

- Printed: "from 0.78 to 1.11". Recomputed: 0.7809 to 1.1045 (checker: same, nearest-rank cuts).
- Proposed: "from 0.78 to 1.10". Confidence: medium (quartile tie rule not in the registration).

## 5. great-intensification, employer mandate peak (body[19])

- Printed: "43 Republican offices" on 2013-07-17. Recomputed: 45 distinct offices (bioguide ids);
  50 distinct release texts. Checker: 45 offices, 50 texts.
- The essay's estimator counts source units with a joint release once through the project unit
  key, which needs the member roster (not on disk). 43 is plausible as a unit count. The other
  three receipts in the essay match as office counts (32, 61, 28).
- Proposed: no change until the roster is back; or "45 Republican offices" if the sentence is
  meant literally. Decision for Michael.

## 6. president-naming, total words (body[3] and provenance.window)

- Printed: 286,882,666 words. Recomputed: 286,882,667 (checker: 286,882,667). Releases 640,404
  match exactly.
- One word in 287 million. Two records in the population were edited after 2026-07-10
  (updated_at), and edits cannot be undone in the mirror, so this may be a later text change, not
  an error in July. **Recommend no correction**; footnote only if Michael wants exactness.
