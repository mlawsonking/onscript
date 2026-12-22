# Close reading: position labels for congressional statements

Reads a sealed sample of press statements and records which of 29 policy questions each one takes a position on, with the exact words it rests on. Status: experimental. Under docs/33 R-33.12 nothing here is published or fed to a public metric. It redefines no existing measure.

| File | What it does |
| --- | --- |
| RULES.md, questions.json, ANSWER-FORMAT.md | What a reader is told. Their hash is stamped on every label. |
| passmarks.json | The marks to pass, fixed before the first reading |
| get_raw.py, raw-files.txt | Fetches 72 month files at one fixed revision and proves each by hash |
| normalize_month.py | Runs OnScript's own normalizer, so joint and cosigned copies count once |
| sample.py | Draws and seals the sample, evenly by party, chamber, half-year and office |
| batches.py | Hides the author's name and party tag, shuffles, and writes reading batches |
| run.py | Reads batches with Claude Code on the signed-in plan. Resumes. Stops at a usage limit. |
| check.py | Refuses incomplete answers and drops any label whose quote isn't in the statement |
| score.py | Scores two readers against passmarks.json |
| settle.py | Turns two readings, and a third where they differ, into final labels |
| human_set.py, score_human.py | The blind set for a person, and its score |
| traps.json | 24 invented statements with known answers, including one that tries to instruct the reader |
| test_kit.py | Tests. Standard library only. |

Known limits:
- Only statements from 2021-01-03 on. Earlier data comes from another collection, and docs/12 Law L1 bars mixing them.
- Families are found month by month, so copies released across a month's end can count twice.
- The author's name is hidden, but the words can still give away a party. The party-swap test measures how much that matters.
- Senate Democrats have 3 offices in the data for 2021 and 9 for 2022. Don't compare the parties in the Senate before 2023.
