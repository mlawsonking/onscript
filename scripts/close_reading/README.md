# Close reading: position labels for congressional statements

Reads a sealed sample of press statements and records which of 29 policy questions each one takes a position on. Every label carries the exact words it rests on, the kind of support they give, and the reason for the reading. Rules: close-read-v1.1. Status: experimental. Under docs/33 R-33.12 nothing here is published or fed to a public metric. It redefines no existing measure.

**What a label claims:** this statement contains these words, which support this reading for this reason. It doesn't claim to be the member's position, or the only fair reading.

**There is no independent human accuracy figure.** Agreement between two model readings isn't one and must never be presented as one. passmarks.json records the human mark that was dropped, why, and what that costs.

| File | What it does |
| --- | --- |
| RULES.md, questions.json, ANSWER-FORMAT.md | What a reader is told. The hash of the rules and questions is stamped on every label. |
| REVIEW.md | What a reviewer is told: try to break each label |
| passmarks.json | The marks to pass, fixed before the first reading under these rules |
| get_raw.py, raw-files.txt | Fetches 72 month files at one fixed revision and proves each by hash |
| normalize_month.py | Runs OnScript's own normalizer, so joint and cosigned copies count once |
| sample.py | Draws and seals the sample, evenly by party, chamber, half-year and office |
| pilot-, check- and pilot2-sample-units.jsonl | Statements already used for a test, so a later sample can leave them out |
| batches.py | Hides the author's name and party tag, shuffles, and writes reading batches |
| run.py | Reads or reviews batches with Claude Code on the signed-in plan. Resumes. Stops at a usage limit. |
| check.py | Refuses incomplete answers and drops any label whose quote isn't in the statement |
| score.py | Scores two readers against passmarks.json |
| settle.py | Turns two readings, and a third where they differ, into settled labels |
| review.py | Mixes known-wrong labels in with the real ones, scores the reviewer, and marks each refuted label `disputed` |
| traps.json | 28 invented statements with known answers, including one that tries to instruct the reader |
| test_kit.py | Tests. Standard library only. |
| human_set.py, score_human.py | From rules v1.0, for the human mark that was dropped. Not used any more. |

Order: sample, batches, run, check, score, settle, review build, run, review score, review apply.

Known limits:
- Reviewers catch clear errors but don't agree with each other on borderline labels. So a refuted label is left out of every count, and any finding has to hold with those labels put back in too.
- The planted errors are clear ones: a reversed answer, a wrong question, or a label on a statement that takes no side. Catching them doesn't show that a subtle error would be caught.
- The reviewer sees only labels that were made. Positions that both readers missed are tested only by the trap statements.
- Only statements from 2021-01-03 on. Earlier data comes from another collection, and docs/12 Law L1 bars mixing them.
- Families are found month by month, so copies released across a month's end can count twice.
- The author's name is hidden, but the words can still give away a party. The party-swap test measures how much that matters.
- Senate Democrats have 3 offices in the data for 2021 and 9 for 2022. Don't compare the parties in the Senate before 2023.
