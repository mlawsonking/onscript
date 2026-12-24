# Session history

> Editorial note (2026-07-23): prose normalized under docs/25.
Findings, decisions, and
> chronology are unchanged.
The original wording is available at commit `68ef5ce`.

This file contains OnScript's dated session record.
New sessions append an entry here and keep
the current-status section in `CLAUDE.md` short.
Each entry uses four fields where they apply:
outcome, evidence, decision, and next action.

## History


### 2026-07-23 (Session 44, Fable, ~02:05Z)

documentation voice ruled. `docs/25-DOCUMENTATION-VOICE-BRIEF.md` (binding) authorizes Codex to
rewrite all 29 tracked Markdown files in a plain human voice.
The audit was reproduced before ruling: 2,617 U+2014 across the corpus, per-file counts matching.
Rulings: R-V1 one-time in-place normalization of the historical records (docs/03, docs/04, docs/13,
and the claude.md session history) with a dated note in each citing its pre-rewrite SHA; verdict
words, dates, quantities, SHAs, supersession chains, and entry order are immutable; supersedes
docs/24 §1.6 for style only; grants no authority to revise history.
R-V2: docs/06 gets the strictest gate (article numbers and operative content stable, per-article
before/after table, Michael spot-checks).
R-V3: claude.md splits into a short operating file plus `docs/26-SESSION-HISTORY.md`; every standing
rule and trap is extracted to a consolidated section first, with an operative-facts ledger proving
nothing in force was lost; future sessions append history entries to docs/26 in the docs/25 house
style.
R-V4: terms anchored in code or product keep their names and get plain definitions; unanchored
rhetoric is rewritten; "failure test" becomes failure/regression/mutation test in prose.
Prompt files, registration JSONs, code, and agents.md are out of scope; a narrow carve-out lets
tests that assert doc wording be updated, each listed.
Four staged commits (operating surface → canonical/governance → research/history → subsystem +
consistency), fact-preservation diffs, link checks, suite green per stage, no push.
The docs/24 push plan is unchanged and the micro-commit `166b4de` is confirmed present.
Bus: #197 (Michael reviews stages, then pushes after the stabilization pushes).
Nothing pushed, dispatched, or posted this session.

### 2026-07-23 (Session 43c, Fable, same chat, ~01:35Z)

wave 2 + remediation validated.
NO blockers; docs/24 §10 orders one closing micro-commit; §11 declares the surface program complete
after it.
Suite reproduced 477/0 via the house runner.
The delta adversarial review (opus) confirmed the launch-critical W2-A inverse: "local" is a
presence check on `GITHUB_ACTIONS` (even `=false` takes the production path), the CI flush path is
byte-identical and test-locked, and the local-preview proof is a real-tree byte-identity test, not a
double-stub, the S40 footgun is closed.
Feed entries are counts-only under both a content test and an AST source guard; R1 verified
relocated+wrapped at the sole production caller; workflows untouched by all four commits; the rebase
over the evening cloud commits is undamaged (packet remapped
`2a8e596`/`b39db56`/`224d130`/`03da03d`, docs `c6736c0`/`59a07bb`).
Micro-commit (§10, gates only the wave-2 push): wrap the unwrapped favicon copyfile at
`build_site()` top (a missing brand asset would kill render₁ pre-post and fire a false dead-man.
R1's class), drop 404.html from the sitemap, add a code-computed Atom `<author>`, and darken the
`faint` token to ≥4.5:1 (ruled; decorative dividers/axes stay, 1.4.11-exempt). push plan: tonight
`git push origin 4c16703:main` (docs+packet+remediation; window open, next cron ~09:30Z) → tomorrow
read the 09:30Z collect log (P2 bootstrap timing, R4) and the 11:30Z assemble log (green · two
renders · posts.html carrying the same run's thread, which is also the green posting day W2-A waits
for) → on green, push the rest incl. the micro-commit. §11: no further external-worker surface work
without a new ruling; internal reserved items unchanged (silence_board by 08-03, needs an Opus
session this week; Mon 07-27 flip; sync_by_party; day 07-09).

### 2026-07-22 (Session 43b, Fable, same chat, ~23:15Z)

The codex delivery validated independently (Art. xvi), four commits
`a9d3af6`/`eea390c`/`f32ccc1`/`3ef985b` on top of the rebased S43 docs commit `dacdf73`, all
unpushed.
Scope audit PASS (15 files, zero forbidden paths, rename-detection clean; config diff = one additive
`REPO_URL`; docs additive; packets independently revertable; author = Michael's account).
Suite reproduced: 459/0 via `tests/run_tests.py`, note for every future session: there is NO pytest
on this box; the house runner is the only truthful local invocation (`python -m pytest` fails,
`unittest discover` finds 0).
Adversarial review (opus): P0-A/P0-B/P1 pass in full, incl. the partial-manifest fix verified
against the live manifest schema, the curve-SVG axis-label leak closed, and P2's cache keyed on a
source fingerprint so a removed source re-verifies rather than trusting the cache. one blocker
(docs/24 §8 R1): `build_phrase_evidence` is called unwrapped in `build_derived` before the
day-summary write, a throw fails the unattended run and loses `days/{focus}.json`; the sibling calls
in `deterministic.py:37-48` are wrapped for this (§0 streak invariant); the fix is wrap +
relocate-after-day-write, failure tested.
Riders: R2 dark-path labelers (`_member_label`/`_unison_offices`) can still emit bare bioguides,
must harden before the 08-24/09-07 flips, do it now; R3 peak-vs-grounded adjacent-number reconciling
clause; R4 the P2 cost claim (45.7s bootstrap/0.53s warm) is not locally reproducible, the first
cloud collect is the live measurement, skip-and-log bounds the downside. wave 2 authorized (docs/24
§9): W2-A post_bluesky local-write safety (S40 finding 9; GITHUB_ACTIONS-gated, inverse failure test
vital), W2-B Atom feed/sitemap/robots (og privacy rule extended: code-computed fields only, never
composite prose), W2-C accessibility polish.
Wave 2 pushes only after the first green live P0-B/P2 exercise; W2-A's push also waits for a green
posting day.
Reserved for internal sessions, not Codex: silence_board wiring (r-b deadline Mon 08-03, an Opus
session must run this within days), the 07-27 nomenclature flip + r-a riders, sync_by_party
backfill.
Push window was open at writing (both 22:3xZ crons complete); the remediated packet pushes tonight
on Michael's act (#195), wave 2 after tomorrow's green.

### 2026-07-22 (Session 43, Fable, new chat, ~21:45Z)

the codex packet adjudicated. `docs/24-PUBLIC-SURFACE-STABILIZATION-BRIEF.md` (binding) is the work
order for an external implementer (Codex); every packet premise was independently re-verified before
ruling (Art. xvi, four parallel read-only sweeps, not the requester's summary).
Decisions: P0-A APPROVE (stale posture: About still says "have not begun posting" at `site.py:1910`,
README:71 still claims "no remote exists yet", docs/07 marks S2-current, accounts unlinked, zero
GitHub/`data-latest` links) · P0-B APPROVE (CONFIRMED on HEAD `265e576`: the same commit carries
`post-2026-07-21.json` `posted:true` and a `posts.html` whose newest entry is 07-20, under "any post
that does not appear here is not ours", render is step 5, post step 7, one commit step 9; plus a
defect the request missed: `posted_threads()` ignores `partial`, so a partial manifest would render
its full intended thread as authenticated; fix = second render step post-post/pre-commit with
restore-on-failure, partial-accurate rendering, time-scoped claim) · P1 APPROVE (CONFIRMED and ugly:
51/277 phrase pages carry 2013–2024 observations and 20 render bare bioguides.
"2013-04-17 by S001168" directly above "Our corpus begins 2025-01"; mechanism is `alexandria.merge`
writing the 25-yr ledger into state + `build_derived` with no epoch filter; also a live R6/seam
exposure.
Ruled: render-time `STAGE1_EPOCH` gate only, derived files/ledger/alexandria untouched, pre-epoch
first-sayers render unattributed-accurate, zero-in-window phrases drop from the index but keep their
permanent page) · P2 approve-staged (the search page promises "the members who carried it"; phrase
pages deliver an aggregate count.
Stage A copy-alignment mandatory; Stage B peak-day receipts gated: new deterministic evidence slice,
identity+source only, no quote text, `_unit_key` joint-once counting, verifier-grade containment,
quorum-of-3-or-silence, privacy-before-write, measured cost ≤60s steady/≤15min bootstrap,
defer-not-improvise on any gate failure; wayback via the existing pure `_wayback_url`, no
stored/network) · P3 DEFER (measured: Pillow absent from the stdlib-only CI, per-page PNGs churn a
committed 5.5 MB public tree, the requester's own defer rule applies).
Release stays Michael's act: push in a clean cron window, then the next scheduled assemble is P0-B's
live exercise, read its log per Art. xvi.
Bus: #195 filed (review evidence → push → watch). now.md corrected (still said the repo was
private).
A collect was in flight all session; nothing pushed, nothing dispatched.

### 2026-07-22 (Session 42, Fable, same chat)

the repo IS PUBLIC. #132 closed. the S2→S3 ladder IS complete, every launch act is done: site live
(07-21) · posting live (07-21) · announce live (07-21) · repo public (07-22, Michael's flip,
verified `PUBLIC` via the API).
The protection is now critical in full public view: prompts, thresholds, the nightly symmetry audit,
the corrections log (4 entries), the whole session canon including every defect and every ruling,
the posture the constitution was written for.
What remains is the operating rhythm, all already scheduled: Mon 07-27 `nomenclature_tags` (first
health-gated Monday flip, r-a riders) → 08-03 `archive` + silence_board wiring deadline (r-b) →
~08-05 P1 (Michael's first editorial act, draft on X:) → the §7.3 cadence through the ~10-12 freeze.
Standing Michael items, all at leisure: the Monday digest glance · the GitHub purge ticket (both
rewrites) · attorney hour #110/#105 (now incl. the revocable r-l ruling) · the DCinbox reply send
(S41) · optional pins/quote-posts.
Grinding lanes open: Deep Archive (111/112 when the crawl reaches 2012; 117–119; SD.8),
HX.1/HX.3/HX.6 design sessions, the October registration wave (incl. banked HX.9).

### 2026-07-22 (Session 41, Fable, same chat)

the DCINBOX answer arrived, the free-bulk era is dead; access is now paid. ruling: DEFER the
purchase; #133 closed (its premise no longer exists).
Also: S40's r-l verification means the visibility flip is now purely Michael's go.
Cormack replied warmly (she read the site), attached a sample CSV (`request_dcinbox.csv`.
Michael to save to `X:\onscript-data\dcinbox\sample\` for the eventual format check), and explained:
ai-scraper traffic destroyed her $15/mo open-hosting model; DCinbox is now a research service.
Option 1: $350 curated 2010–2012 extract · Option 2: $1,300/yr engagement.
Ruling grounds: docs/15 D3-A already classifies the lane not-blocking (the academic lane covers
2005–2008); nothing published or scheduled depends on 2010–2012; the generator policy buys one-time
capex when needed, and the need arrives only when an sd-lane finding in that window reaches its
publication gate wanting the independent cross-check.
Re-file condition (binding): when a specific 2010–2012 claim reaches publication-gating, that
session files "purchase the DCinbox 2010–2012 extract ($350, Option 1)" naming the claim it
validates, never before.
Option 2 is disproportionate to the cost posture absent a major scope change.
Reply drafted to `X:\onscript-data\drafts\EMAIL-dcinbox-reply.txt` (defer-with-warmth: accurate
self-funded posture, sample-fit promised, asks whether Option 1 stays available months out, offers
engineering reciprocity).
Michael's send.
The relationship is the asset; the deferral preserves it at $0.

### 2026-07-22 (Session 40, Opus, the Wednesday prep session, ~01:10–04:00 local, deliberately AHEAD of the 09:30Z cron)

The s35 posting-hygiene order is done (all five, plus S34 follow-ups 1/2/3) and r-l IS built + wired
into both workflows.
433 tests green, every fix mutation-verified.
Nothing posted, no workflow dispatched, `POSTING_ENABLED` untouched, no FEATURES flag moved, repo
still private.
1. `_reconcile_prior` Reproduced before it was fixed, the S8e backstop has been a silent no-op since
   it was written: `_list_manifests` returned glob strings, `util.read_json` calls `path.exists()`,
   so every manifest raised `AttributeError` into the skip-and-log (`alerted=[]`, `ntfy calls=0`).
Now returns `Path`s.
The test is the live fix: every existing reconcile test stubs `_list_manifests` and `read_json`
together, strings on both sides, so the two halves were never run against each other, the suite
stayed green while the feature did nothing.
The new test stubs only ntfy + `config.DERIVED`; filesystem, path types and both JSON helpers are
real.
It is the guard against a hard-kill between the two parties' posts, a durable one-sided thread,
and posting went live 07-21.
2.
Collision recovery now resumes instead of truncating: it returned `posts_written=0`, leaving a bare
head post with no receipts reply, the only post carrying the citation link, which no later run would
add, because the manifest already recorded the party as posted. `_existing_replies` lists what is
already hanging off the recovered root (bounded because of the design: a reply's tid-rkey always
sorts above its root's) and only the missing tail is posted.
If the live replies are not a prefix of the thread in hand the day was re-authored between runs, so
it refuses rather than splicing two threads together; `on_root` has already fired, so the manifest
holds `root_uri`+`partial=True` and the dead-man fires.
3. sentence-aware packing (the live D thread read "our 99 statements today do" / "not converge on
   additional shared messages"), with an abbreviation guard so it never cuts after
   "Rep."/"U.S."/"No."; the old word-packer is kept as `_pack_words` for a sentence longer than one
   post.
The critical test is not the pretty one, the concatenation of the posts is always the
input's words, in order.
An ugly break is cosmetic; a dropped word is a fabricated quote.
4. first-sayer wording on all three surfaces.
P2 v1.3 (public, versioned), the receipts post, and the phrase page (`First said` → `First recorded
in our corpus`).
The launch threads were correct and symmetric (the D voice credited a Republican, the R voice a
Democrat, first-appearance is corpus-wide), but unqualified it reads as a claim the member coined
the phrase, and the live receipts line said "first recorded 2025-01-03", which is the corpus's own
first day: left-censoring rendered as discovery.
5. `post_bluesky.SITE` → `config.SITE_URL` (a second hardcoded literal on the one post that carries
   the citations).
6. r-l shipped: `pipeline/redact.py` + `privacy.redact()`, in the state-persist step of both
   workflows, before the tar, with NO `|| true`, a failure stops the job before the upload (a missed
   upload costs one cycle; a leaked one is permanent).
The design decision that keeps r-l inside its scope: a redaction label is itself suppressed, so
labeled rows are dropped/held/purged by the display paths as named ones were, labels flow
back into the cloud's state and no published site byte moves.
The narrower question "is a name actually written here" is now `contains_admitted_form()`, which the
repo-scan guard uses; conflating the two made that guard fire on the code that writes the label.
Records are parsed, never grepped: with `ensure_ascii=True` a possessive is stored as the six
characters `’`, whose tokens are nothing like the value's, so a grep-shaped scan misses the
possessive forms the gate exists to catch.
Only contaminated records are rewritten (an untouched record keeps its original bytes); distinct
forms get distinct labels so two n-gram keys can never collapse into one, and a collision is a hard
stop; every changed file is immediately re-scanned and must come back clean. proven AT scale on the
real 448 MB `ledger.json`: 156 occurrences redacted, keys 471,810 → 471,810 identical, re-check 0
remaining, 76 keys relabeled, untouched entries byte-identical. `data/reference` measured 0
occurrences across 26 files, so the redactor never modifies a tracked file and cannot fight the `git
checkout -- data/reference` restore.
7.
Two findings about the r-l blocker itself, both of which change the #132 gate spec.
(a) `statements.jsonl.gz` Is a carrier nobody had measured, And it ties for the largest at 205 (the
same count as the raw month it is normalized from).
96.6 MB of gzip inside `state.tar.gz`; a scanner that reads files as text sees gzip as noise and
reports it clean, which is why S38's whole-worktree scan lists seven carriers and not this one.
The redactor decompresses, scans, recompresses.
(b) the assets carry ~8× what the spec says. The numbers reconcile.
S39's rider says "the name 44×/42×".
Measured on the live `data-latest` assets with the production gate,
`data/raw/congress-press/2026-07.jsonl` alone holds 205 occurrences across 52 of its 2,414 records,
and the full census IS 693 IN 4 OF 48 files (raw 2026-07.jsonl 205 · statements.jsonl.gz 205 ·
ledger.json 156 · extractions.jsonl 127), with `data/reference` at 0 across 26 files (so the
redactor never touches a tracked file) and all 20 earlier raw months clean, the incident is
localized to the July 2026 shard, matching the rider's "1 monthly shard", and the per-form breakdown
explains the gap to the unit: form `447bf804…` accounts for 42, matching S38's number.
S38 measured the one form it was scrubbing from git history; all four admitted forms, both
suppressed people, are present, adding 163 more.
Also measured: `ledger.json` 156, `extractions.jsonl` 127.
Not a defect in S38 (its job was the git scrub), but the gate spec's figures describe one form, not
the payload.
8. cost, measured, not guessed: payload ~890 MB uncompressed (state 593 + raw 300).
A whole-string memo (the ledger carries every n-gram twice; `daily` is millions of bioguides from a
vocabulary of a few thousand) took `ledger.json` from 204 s → 52 s at an identical 156 occurrences.
The file-level skip cache is keyed on the form list's fingerprint as well as the file's, so
admitting a new name invalidates everything, the one moment a stale "already clean" answer would be
wrong about the whole corpus, and entries outside the roots a run walks are carried forward, because
collect covers `data/raw` and assemble does not.
Peak memory in the production shape is 4.21 GB against the runner's 16 GB, clean containers are
returned AS themselves, not rebuilt; without that the ledger is held twice (~7 GB measured).
Expect the first cloud run to pay a one-time bootstrap over the whole payload (861 s measured
locally, under contention from other probes).
9.
Footgun found by walking into it.
A local dry-run rewrites tracked post manifests.
Previewing the new packing by running `pipeline/post_bluesky.py` locally (fully gated, no creds,
`POSTING_ENABLED` unset, zero network) still calls `_flush()`, which rewrote
`data/derived/manifest/post-2026-07-20.json`. `generated_at` restamped and `posting_enabled` flipped
`true` → `false`, and created a spurious `post-2026-07-21.json`.
That file is the launch day's record and the source `/posts.html` renders as the signed archive;
committing it would have falsified the evidence that the first posts went out under a live gate.
Caught by `git status` before staging, reverted, never pushed; the preview was re-done via
`build_thread()`, which is pure.
A dry run must not be able to write a tracked artifact, a non-flushing preview path is a named
follow-up, deliberately not changed at 3 a.m. on the posting path the morning cron is about to use.
Until then: preview with `build_thread()`, never by running the module.
10.
R-l ran in production and the #132 gate condition IS met, same session, hours later.
The 09:30Z collect (scheduler-delayed to 11:23Z, so it picked up the new code on its own) redacted
732 occurrences in 4 of 48 files in 1039.9 s. `raw/2026-07.jsonl` 223 · `statements.jsonl.gz` 223 ·
`ledger.json` 158 · `extractions.jsonl` 128, then persisted and committed; every step green, no
dead-man, job 1h3m vs the ~43m baseline.
The deltas against the previous day's assets are the finding: raw +18 and statements +18, identical
because statements are normalized from raw, those eighteen arrived in this morning's ingest.
The person is still being named in fresh press releases, so the rider's insistence on a
forward-looking filter rather than a one-time edit of the 11 records was vindicated on day one.
verification, as the ruling specifies: downloaded both freshly-built assets from
`data-latest` (byte-sizes matching the live release: raw 93,026,744 · state 141,799,381, uploaded
12:27:20Z) → `python -m pipeline.redact --check` over all 48 files → 0 occurrences.
A `--check` that finds nothing and a `--check` that is broken look identical, so the positive
control was run too: the published assets contain 732 redaction labels, matching the run's report
file-for-file (223/223/158/128), the same machinery found 732 things to replace and all 732 are
present, which rules out a no-op scan. known limit: `--check` shares its matching engine with the
redactor, so it is not an independent audit; what partially offsets that is S38's
independently-measured 42 for form `447bf804…`, reproduced here from a different session and
tool.
A dispatched collect was cancelled as redundant once the scheduled run was seen mid-redact, and the
lesson generalizes: with `cancel-in-progress: false` a newly queued run displaces an already-pending
one, so dispatching anything while an assemble waits can cancel the post.
11. the morning ran green, And the live thread found a defect the tests did not. run B fired
    13:00:36Z (scheduler ~90 min late, in line with the collect's ~113), green in 1m3s: readiness
    `target=2026-07-21 forced=False :: ready` (233 lane-1 statements vs a 250 Tuesday baseline,
    93.2%), both parties `verifier_passed=True fallback=False`, `atomic_hold=False`,
    `asymmetric=False`, both threads live, receipts page 200, homepage on 07-21, Methodology
    carrying both new r-l disclosures. the redact step cost 0.4 s ("redacted 0 file(s), skipped 29
    unchanged") against the collect's 1039.9 s bootstrap, the file-level cache settles the
    performance question, and the record-level cache named as a follow-up in

8. is not needed.
P2 v1.3 is visibly live: "first recorded in our corpus from Nick LaLota (r-ny)".
But the d thread still cut mid-clause ("...as a common" / "thread today.").
Cause, from the live composite: `_sentences` returned 3 sentences with the middle one 272 chars
against a 262-char post, because two sentences had merged, the boundary sits after `implemented."`,
terminal period inside the closing quote, so the lookbehind `(?<=[.!?])` inspected the quote and
found no boundary.
Prompt rule 2 requires verbatim member quotes, so `..."` at a sentence end is this voice's normal
register, not an edge case, my packing fixtures were prose I wrote, and I wrote it without
quotations; that was the one shape they never contained.
Fixed (optional closing quote/bracket in the lookbehind); on the live 07-21 composite the thread
goes from 3 body posts with a mid-clause cut to 2, each ending on a complete sentence, still
word-exact; mutation-verified against the version shipped this morning.
435 tests green. next: (i) the r-l verification the flip is gated on. done (above), so the flip is
now purely Michael's go, subject to whatever #110 makes of the revocable r-l ruling; the
re-verification command for any future run is `gh release download data-latest` + `python -m
pipeline.redact --check`, after a cron has rebuilt the assets, `gh release download data-latest`
then `python -m pipeline.redact --check` on both tarballs, expecting zero (that tooling is now
tracked, not a scratchpad script, the S18/S37 lesson); (ii) #132 stays open and is still only "make
repo public", now gated on that verification, deliberately not re-filed; (iii) named follow-up,
deliberately not built tonight: a record-level clean-cache, if the added cron minutes prove
annoying.

### 2026-07-21 (Session 39, Fable, same chat, ~18:10Z)

both workers validated + closed out; the release-asset gate ruled (r-l); the operation consolidates
back to one chat.
Validation (independent, Art. xvi): the S38 scrub verified from MY side, pre- vs post-rewrite trees
byte-identical at the same commit point (`git diff a111469 1eeec8c` empty), 252 commits in / 252
out, both workers' pushes present in the rewritten history (the S36 handshake reconciliation worked
as designed: the shard commits rode into the snapshot).
S37's masked-200 metadata trap + settled-unavailable semantics and S38's hmac-provable exhaustive
discovery are both ratified as built. r-l. the release-asset ruling (revocable; expressly flagged
for the #110 attorney hour): the S38-measured blocker (the name 44×/42× inside
`raw.tar.gz`/`state.tar.gz` on release `data-latest`, refreshed every cron, public the moment the
repo is) is resolved by redacted-view releases: the published release assets get the same
salted-label redaction as every other published surface, applied in the state-persist step of both
workflows; the pristine append-only archive stays on X: untouched, the constitution is satisfied,
not amended (append-only governs the archive; Art. xiii, unamendable, governs every published
surface, and a release asset is a published surface); the About/Methodology "verbatim" wording gains
one accurate clause ("verbatim except privacy-floor redactions, each labeled in place"); side effect:
the restored cloud state carries labels, so the S38-flagged regenerable search-index rows become
clean automatically.
Sequencing: r-l implementation folds into the Wednesday posting-hygiene session (both are ops-path
work); the visibility flip (#132) happens only after r-l ships + verifies (zero admitted-form
occurrences in freshly-built assets), on Michael's go. r-l rider (the S37 closeout's loose thread,
carried here because the bus can't hold detail, vtask has no comment facility, and It is the #132
gate's spec): the raw carrier is localized.
11 records in 1 monthly shard under `data/raw` (re-locate via the S38 HMAC window-scan
tooling during implementation; occurrences 44 per S38).
The two build points the redaction filter must cover: `collect.yml:79-82` (builds + uploads both
`state.tar.gz` and `raw.tar.gz`, the raw tarball's only uploader, refreshed every collect run) and
`assemble.yml:105-106` (state only).
The filter is a redact-on-persist pass using the live gate's own salted-HMAC matching, applied at
tar-build time every run, forward-looking, not a one-time patch (future press releases can name the
person again; a one-time edit of the 11 records would silently re-leak on the next converged
statement).
Semantics: the cloud's restored store becomes the sticky redacted view; the pristine append-only
archive is X: (already true).
Verification before the flip: download both freshly-built assets from `data-latest` and scan them
with the S38 tooling, zero admitted-form occurrences in each.
Also ruled: the contaminated local `wip/nomenclature` branch, recommendation delete (work merged,
keeping it invites an accidental push of pre-rewrite history); Michael's one-word act.
The scrub's scratch clone must be deleted at closeout (it holds pre-rewrite contaminated history, a
re-leak vector).
GitHub purge ticket now covers both rewrites, at leisure.
Deep Archive lane state: 107–110 + 113–116 shards audited; 111/112 wait on the restarted crawl
(2009–2012 first, X:-only, alive across the rewrite); next session = `scripts/deep/crec_state.py`
first, then 111/112 + 117–119, then SD.8, per S37's own next line.
The operation is now: Wednesday session (posting hygiene + r-l) → visibility flip on go → Mon 07-27
nomenclature flip → the §7.3 schedule.

### 2026-07-21 (Session 38, Opus, the Article XIII history scrub, the scrub worker in the S36 two-worker protocol)

The exhaustive scrub is done and pushed.
Git history is clean, verified by re-cloning from GitHub, not from local state.
401 tests green, HEAD tree byte-identical, collateral provably nil.
The repo is still private; the visibility flip waits for Michael's go, and a new pre-flip blocker
was measured that the git scrub cannot reach.
1.
Discovery was exhaustive because of the design, which is the whole S35 correction.
Session 17 under-reached because `extract_names.py:24` scoped discovery to the paths one commit
touched; this pass slid the live gate's own token windows (sizes 1–3) over every blob (4,746), every
path (1,327), and every commit message (255).
Completion is provable, not asserted: each recovered span is hmac'd against the committed form
hashes, so "we found them all" is a checkable claim.
Result: 1 of the 4 admitted forms was in history (2 tokens, 15 chars) across 20 blobs / 12 paths /
152 of 255 commits, as 1 literal variant, 45 occurrences; the other 3 forms were already
absent (S17 did clean those).
0 path hits and 0 commit-message hits ⇒ `--replace-text` sufficed; no `--filename-callback`, no
`--replace-message`.
Both canon claims reconcile: the 4 phrase files carry plaintext in every version `ca3ca2c`→`c44579c`
(S34's "~148 commits", measured 152) plus the 07-20 launch-day pair.
Label `<private-individual-A>` chosen on evidence, history contains `the killing of {form}`,
precisely the test S17's own labeller used.
2. four gates, all passed, on a fresh clone of origin: zero occurrences of every admitted form (0
   blobs/0 paths/0 messages); HEAD tree `34f44e73…` byte-identical; 401 passed, 0 failed; collateral
   20 blobs out / 20 in, each explained, 4,726 untouched.
The suite's one fresh-clone failure (`test_no_form_collides_with_the_roster`) was proven
environmental by running the pristine clone as a control, it fails identically; `roster.json` is a
gitignored cache.
3. pushed 16:44:34Z, fetch→push gap ~10 s, zero runs in flight (crons 09:30/19:30Z, 11:30/21:30Z):
   `main c63fd24→18d533f`, `wip/nomenclature c4fe386→920067d`, `data-latest 4502a78→a110efd`.
The Phase-1 rewrite reproduced Phase 0's SHAs bit-for-bit, determinism as corroboration.
4.
The remaining finding.
The release assets carry the name and git cannot reach them.
A whole-worktree scan (1,710 files, 13.57 GB) found 7 carriers, all gitignored/untracked (zero
tracked, independent confirmation the history is clean).
Five are not search indexes: `data/raw/congress-press/2026-07.jsonl`

42. and `data/raw/bluesky/lane2.jsonl`

2. ship in `raw.tar.gz`; `data/state/ledger.json` (14), `alexandria/ledger-119.json`

14. and `lanes/ledger-119.scraped.json`

14. ship in `state.tar.gz`.
Grounded in source, not inferred (`collect.yml:79-82` tars `data/state`/`data/raw` and `gh release
upload data-latest`): 44 occurrences in raw.tar.gz, 42 in state.tar.gz, refreshed every cron run,
attached to release `data-latest`, private only because the repo is. not acted on, deliberately, the
raw mirror is constitutionally append-only and editing 3 GB of ledger state is an instrument
decision, not a cleanup.
It is the "raw-mirror/attorney question" canon already flagged, now measured, and it gates the
visibility flip.
Rides on #132; deliberately not re-filed.
5. phase 2: the 14 gitignored search-index rows purged (`phrase_index.jsonl` 7 of 3,087,497;
   `phrase_index.scraped.jsonl` 7 of 865,189 → 0 remaining); main tree reset via `fetch`+`reset
   --hard` (Michael ran it, the harness gate refused the destructive op); stale local tag
   `data-latest` force-updated off origin.
Those purged rows are regenerable, they are built from `ledger.json`, which still carries the name,
so the index builder brings them back unless it applies the privacy gate.
6. the local `wip/nomenclature` branch IS still contaminated (`fb6ac6a`, 16 carrier blobs, 178
   unpushed commits), see the Worktrees bullet; local-only, never published, its work already merged
   to main, disposition reserved for Michael.
7. the ruled residual, disclosed: the scrub removes admitted forms; one name token is a 7-letter
   word the gate deliberately refused to admit (several unrelated legitimate bearers, gate (c)
   protecting real speech).
Post-rewrite it still occurs 159× in 62 blobs (from 204/82); the other token drops to 0; and zero
blobs anywhere now contain both tokens at any distance (was 20), the person is not reconstructable
by co-occurrence. next: the visibility flip is Michael's go, and it should not happen until the
release-asset question is ruled.

### 2026-07-21 (Session 37, Opus, the Deep Archive lane, the archive worker in the S36 two-worker protocol)

CREC congresses 113–116 built + audited; 111/112 Were blocked on a crawl that never ran them; and
the `/bulkdata` Masked-error trap turns out to live on the metadata path too.
401 tests green.
Zero daily-pipeline surfaces, zero Actions, X:-only bulk.
Pushed, tree clean, then paused for the scrub per S36.
1. the crawl was DEAD, and the named deliverable was blocked before it began. `CRAWL-RUNNING.lock`
   named pid 17728, not running (started 07-17T04:11Z, dead ~25 min later).
Its year order was `[2013…2026, 2009…2012]` and it reached 2022, so 2009–2012 was never crawled at
all, and congresses 111/112 are 2009–2010 / 2011–2012.
Restarted detached with the order inverted (2009–2012 first, then 2022–2026) so the blocked
deliverable unblocks soonest; resumable, keyless, $0, X:-only so it is unaffected by the history
rewrite and keeps running across it.
2. the finding.
GovInfo serves "Page Not Found" as HTTP 200 with an HTML body on `/metadata/pkg/{pkg}/mods.xml`.
The `/bulkdata` behavior docs/15 §D1.a warns about, on a path we trusted. `urlopen` raises nothing
and the status is 200, so the payload is the only signal: 10 sitemap-listed days across 2013–2022
(the Jan-3 convening days + 2022-05-11/05-19) return an identical 44,165-byte error page, re-fetched
live to confirm it is upstream and permanent.
Two self-perpetuating consequences: the error page was hash-manifested into the append-only raw
mirror as archival evidence, and it was cached, so every resume read it back off disk.
The same 10 days failed on every run for six days and could never heal.
Fixed (`crec.looks_like_mods` + `crawl_extensions`): a non-mods payload never enters the mirror; a
poisoned cache entry is quarantined to `raw/mods/_rejected/`, never deleted (what upstream served is
part of the record); the day is recorded `day-nomods:` = settled-unavailable, not pending, the
distinction that makes "complete" mean anything, since counting permanently-unfetchable days as
pending puts 100% out of reach because of the design.
4 tests, mutation-verified 3/3.
3.
113–116 built + audited (shards on X:, audit JSONs committed to `data/derived/crec/audit/`; ledger
schema verified identical to 107–110, so the Search reader queries them unchanged).
Every window passes symmetric two-party.
113 (2013 D=200/R=214 · 2014 D=196/R=212), 114 (2015 D=189/R=221 · 2016 D=183/R=221), 115 (2017
D=189/R=220 · 2018 D=187/R=214), 116 (2019 D=231/R=192 · 2020 D=220/R=179); member-symmetry
0.81–0.93, ~180–230 members/party/year, 45,366 statements. *(Ratios are on distinct members; the
core corpus's D:R figures are statement-shares, different estimators (docs/12 L4), so the tempting "the
deep lane is more symmetric than the core corpus" line is not licensed by these numbers.
That comparison is SD.8's job.)*

4. congress 117 refused, deliberately: 2021 is complete but 2022 stops at 87 of 200 sitemap days
   (where the old crawl died), and a truncated year inside a shard is indistinguishable from a quiet
   one, it just looks like less speech.
The builder verifies each year's settled days against the published sitemap and refuses;
`--allow-partial` exists and stamps `"partial":true` into the audit.
5. the shard stays raw. `crec_boilerplate.suppress()` runs in the acceptance smoke query, not at
   build time: 107–110 were built raw by design (D4-pre, the ledger keeps every n-gram, the
   suppressor filters what a *view* may surface), and suppressing at build time would fork the
   instrument mid-lane and silently invalidate every within-lane cross-era comparison, the
   genre-confound failure wearing the costume of a fix. `lanes.lane_of()` is asserted on the loaded
   set before each build.
6. smoke query re-confirms both D4-pre residuals on fresh data, full bill titles dominate, sub-grams
   fill five rows with one phrase, plus a new residual (c): missed-vote explanations ("i would have
   voted yea", "on roll call no") are a high-volume Extensions formula the seed list misses, ranking
   as top "R coordination" in congress 115.
All three close before any crec phrase-coordination card; none touches the speaker-attribution bets
(SD.2/SD.3/SD.6), still the ripe ones.
7.
SD.8 not started, precondition unmet: calibration needs the CREC half of the full 2013–2026 overlap;
2013–2020 is now shelved, 117 needs 2022, 118/119 need 2023–2026, all in the running crawl.
A concordance on a partial overlap is the "fake-complete" failure §8 exists to prevent.
8. drivers are tracked now (`scripts/deep/{crawl_crec,build_crec_shards,crec_state}.py`), prior
   sessions ran them from gitignored `scratchpad/` and re-hand-rolled them every time (the
   Session-18 lesson); the crawl driver also neutralizes the known `crec.py:217` trap (it overwrites
   `crawl-stats.json` with only the current run, it had already destroyed the 2001–2002 record and
   the entire 2013–2021 campaign's stats) by snapshotting before and merging after. next
   deep-archive session: run `scripts/deep/crec_state.py` first, then build 111/112 + 117–119, then
   freeze and run SD.8.
The crawl now running started under the pre-fix code, so it will re-poison any Jan-3 days it meets,
the next crawl invocation auto-quarantines them, and the builder reads the on-disk evidence
directly, so no build is misled meanwhile.
No bus errand (nothing blocked on Michael).

### 2026-07-21 (Session 36, Fable, same chat, ~14:15Z)

two-worker coordination protocol, the history scrub × the live Deep Archive session (uncommitted
crec.py + 113/114 audits in the main tree now).
A filter-repo force-push is stop-the-world; interleaving is forbidden. the two-phase protocol
(binding on both): Phase 0 (parallel-safe, starts now): the scrub session works only in a fresh
scratch clone. never the main tree, the archive worker owns it.
There: build the exhaustive replacement list (S35 scope, every admitted suppression form), dry-run
`git filter-repo`, verify zero occurrences across all history + head-tree byte-identity + full suite
green in the scratch clone, then stop and report "ready for the handshake." Phase 1 (only after
Michael relays "archive worker paused, everything pushed"): re-fetch the fresh snapshot. the shard
commits being IN the snapshot is what makes reconciliation automatic, re-run the rewrite, confirm a
clear cron window (`gh run list` + nothing due; keep the final fetch→force-push gap to minutes),
force-push all refs.
Phase 2: purge the 7 gitignored `data/derived/search/*.jsonl` rows in the main tree, then reset the
main tree with `git fetch origin && git reset --hard origin/main`. never pull: pulling pre-rewrite
local history onto the rewritten remote re-imports the contamination, verify, re-map the sha-notice
anchors (all SHAs change a second time), stop; the visibility flip waits for Michael's go.
Archive-worker rules: work normally to a natural stopping point → commit + push everything incl.
your canon row → confirm `git status` clean → hold and say "paused for the scrub"; after Michael
relays that the force-push landed: `git fetch origin && git reset --hard origin/main` (never pull),
re-run your own test files, resume.
Your pushed commits survive the rewrite content-identical under new SHAs, cite post-rewrite SHAs in
rows written after the reset.
Residual race, accepted + recovery named: a cron push landing inside the final fetch→push gap would
be overwritten by the force-push, mitigated by the window check and the minutes-long gap; if it
happens anyway, the lost data commit is rebuildable by re-dispatch (the state tarball persists
independently of git).
Michael is the relay between the two sessions.

### 2026-07-21 (Session 35, Fable, same chat, ~13:50Z)

the launch validated independently + the scrub scope sharpened.
Verified from the live surfaces, not S34's summary: homepage = the 07-20 Monday reading with party
columns + Days/Phrases/Search nav; the announce live at 13:24Z (opening text verbatim);
`blue.onscript.news` posting at 13:27Z with the  marker on every post unit (the §4c belt working in
the wild); FEATURES = the three launch flags; `post-2026-07-20` symmetric, both roots.
S34's in-session rulings ratified (launch-with-repo-held; first-sayer wording ship-as-is).
The step-1 record check catching a live Art. xiii violation ~1h before the announce is the launch
order's most valuable line, it goes in the methods story. ruling. the scrub IS exhaustive, not
name-scoped: Session-17's rewrite missing a third person proves name-scoped scrubs under-reach.
The history scrub verifies zero occurrences of every admitted suppression-list form across every
commit, purges the gitignored `data/derived/search/*.jsonl` rows in the same pass, and proves
head-tree byte-identity + full suite green before force-pushing; all SHAs change again (re-clone,
never pull); the force-push lands in a clear cron window (`gh run list`, never mid-run).
The visibility flip happens only on Michael's go after the verification prints.
The GitHub server-side purge ticket now covers both rewrites (same at-his-leisure posture, risk
accepted eyes-open). wednesday order (posting freeze lifts for this session), priority:

1. `_reconcile_prior` repair first, the S8e asymmetric-post backstop has been a silent no-op (`'str'
   has no attribute 'exists'`) and posting is now live daily;

2. collision-recovery truncation (replies after a recovered root);

3. sentence-aware thread packing (the mid-sentence cut on the live D thread);

4. `SITE`/`config.SITE_URL` dedup;

5. first-sayer wording ("first recorded in our corpus").
Failure tests on all of it.
Watch: tonight's cron is the first fully-unattended posted day.
The Deep Archive grinding prompt (S33) stands unrun and unaffected.

### 2026-07-21 (Session 34, Opus)

onscript IS launched.
The announce is live, both composite accounts have posted their first real threads, and three
features flipped, but the repo is still private, deliberately, on Michael's in-session ruling,
because a launch-morning audit found Article xiii contamination in git history. docs/23 §7.5
amendment 3 executed in full except step 5's `repo public`. the launch acts (all on Michael's
explicit go, given in-session at step 4): `POSTING_ENABLED=true` → announce posted from the house
account (`announce.yml`, the affirmed recommended 4-post thread verbatim, extracted programmatically
from the draft so the posted bytes provably equal the approved bytes; dry-run previewed first, then
`confirm=POST`; root `3mqzyfaak2223`, 259/248/259/248 chars) → flip commit `d7c93ac`
(`party_columns` + `owners_brief` + `phrase_search` = True, all three in `DELIBERATELY_RELEASED`) →
re-dispatch 07-20 so the composites posted in the announce's own morning window (D 3 posts, R 3
posts, `atomic_hold=False`, `asymmetric=False`).
Verified live from the public API and the deployed site: all three accounts posting, homepage = the
Monday reading, party columns rendering, `phrases/search.html` 200, og cards incl. `og.png` (163 KB)
serving, corrections page reads 4.
The morning finding.
A live article xiii violation on the home page, found during the step-1 record check, ~1h before the
announce.
07-20's top synchronized phrases included the name of a private individual, a man fatally shot by an
ice officer, converged on by 5 D offices, rendering on the home page, the launch day page, and the
phrases index of the already-public site.
Cause (the docs/16 occurrence-not-phrase lesson, now applied to the privacy gate): an n-gram slides
across a name, so one name spans several token windows, and the suppression list carried only one of
them.
A neighbouring form of the same name was already suppressed, the gate knew this person and still
leaked them.
Fixed under the standing R5 remedy: the remaining forms admitted (gate (a) roster, (b) allowlist,
(c) archive scan over the full corpus and the 25-year Alexandria ledgers, every occurrence is this
one incident, zero legitimate uses; the bare surname was not admitted, it has several unrelated
legitimate bearers, gate (c) protecting real speech as designed), site re-rendered, day JSON
repaired through the sanctioned dispatch path, corrections log 3 → 4 (public), commit `6b1c8ce`.
Every citation was valid and every number correct. the verifier has no opinion about privacy because
of the design, so no receipts audit could ever have caught this.
Why the repo is still private.
The next session's first item.
The same name sits in ~148 commits of tracked history (`ca3ca2c`..`c44579c`, 2026-07-10 → 07-16),
and history IS publication.
Proven directly: in `ca3ca2c` other phrase files carry `private-individual` redaction labels. so the
Session-17 `filter_repo` rewrite ran and simply missed this third person, while this one carries the
plaintext name. #160/#161 were closed as "sufficient" on the belief history was clean; that belief
is falsified.
Michael ruled: launch now, scrub history first, flip visibility after.
A `git filter-repo` rewrite over that range is the next Opus session's first act (Session-17
precedent; all SHAs change again; re-clone, never pull).
The gitignored `data/derived/search/*.jsonl` Search indexes also carry 7 rows each. never published,
but purge them in the same pass. r-e worked as designed and was time-critical: 07-19 had
reached `MAX_WAIT_DAYS=2`, so the next scheduled pass would have force-finalized it degraded; the
explicit dispatch preempted that (D 0 / R 2, `forced=False`, `degraded=False`, the thin accurate
Sunday), then 07-20 last → `assemble-latest` = 07-20.
Step-6's `passes:False` streak read appeared as documented and was left alone.
Digest all green (reds `[]`, degraded_days `[]`, spend $0.074, verifier drop 7.4%). r-f shipped
first (`0b3f335`): `phrase_search_index()` called `.get()` on whatever a phrase JSON deserialized
to, so one malformed file crashed the whole build, the page loop already failed soft; the two guards
now agree.
Mutation-verified.
397 tests green at every gate, incl. with all three flags live. follow-ups (none launch-blocking,
all for Wed 07-22 with r-g):

1. thread splitter cuts mid-sentence, the live D thread reads "our 99 statements today do" / "not
   converge on additional shared messages"; cosmetic, and the posting path was frozen per r-g so it
   shipped as-is deliberately.
2. `_reconcile_prior` is broken. `'str' object has no attribute 'exists'` skipped 7 post manifests
   every run; alert-only + skip-and-log so nothing failed, but the asymmetric-post reconciliation
   S8e built has been a no-op.
3. each party's composite cites a cross-party first-sayer (the D voice crediting Ted Cruz (r-tx);
   the R voice crediting a Democrat), factually correct (first-appearance is corpus-wide) and
   symmetric, so ruled ship-as-is under Michael's delegation; the fix is wording ("first recorded
   anywhere in our corpus") or same-party-only attribution, and belongs in the normal queue, never a
   launch-morning patch.
4.
Monday 07-20 is accurate but procedural (`homeland security dhs`, `house floor in`), a weak content
day, disclosed to Michael before his go.
Bus: #158 closed (owners_brief flipped); #132 stays open and is now only "make repo public", gated
on the history scrub, reused, not re-filed.

### 2026-07-21 (Session 33, Fable, same chat, ~03:15Z)

The dedicated hx session validated + The launch-eve search program is complete.
Cards stay at 5; the discipline caught everything it was built to catch.
HX.4-D HELD ratified, the r-j precondition did its job: the decomposition partitions the parent
cells (no leakage) and shows the "minority persists 3×" effect is carried by the Democrats
alone (D drops hard in both lanes.
10→44 and 9→55 median active days, with opposite calendar directions across lanes, killing the
era-artifact reading; R is flat where powered, r=−0.004 p=0.85).
The symmetric institutional card ("the minority messages, the majority legislates") is dead as
written; the parent measurement stands.
The exposed asymmetry (D message-persistence is majority-sensitive; R's is majority-invariant) is
banked as a reservoir candidate for the October registration wave, its own pre-registration required
+ the scraped-R power gap (136 units) named; the session correctly refused to headline it post-hoc
on the same data.
HX.5 ARTIFACT ratified → graveyard: the "opposition reused more than celebration" signal died
against its own within-valence placebo, the S4.2 law working as designed. *(Record note: HX.5's row
cites freeze SHA `16db1d8`, the pre-rebase label for `f339785`, the session rebased over the evening
crons after writing the row; freeze-before-measure order survives rebase and stays git-verifiable.)*
Tonight's crons: both succeeded, the --autostash push-recovery fix survived its first live exercise
(collect 20:46Z 47m, assemble 22:31Z); the 22:31Z assemble was another 07-19 hold (assemble-latest
still 07-18), so tomorrow's worker runs both r-e dispatches as ordered.
Launch-eve Search totals (two sessions): 1 new card (S5.2 ~92%), 1 high-grade null (S3.7), 1 placebo
kill (HX.5), 1 held-with-honor (HX.4/4-D), 2 methods descriptives (HX.2/HX.8), substrate audit
6/8-runnable, zero launch-surface bytes across all of it.
Next grinding lane (Fable ruling): deep archive.
108–112 CREC shards + per-year D1.d audits, then SD.8 calibration prep if the 2009–2026 crawl is
complete (check the crawl log first); remaining HX items (HX.1 gdelt-anchor design · HX.3
cadence-normalized registration · HX.6) are design-heavy dedicated post-launch sessions, sequenced
after the Wednesday r-g fixes.
The Tuesday launch order is unchanged; nothing tonight touched it.
-  2026-07-20 (dedicated HX session, Opus, post-S32 R-J/R-H): The two hx items run, Both
  freeze-before-measure in separate commits, both pushed.
Program confirmed-tier cards unchanged (stay at 5), the session produced a HELD and an ARTIFACT,
both the discipline working.
Launch-eve rules honored throughout: `scripts/search/` + `data/reference/search/` + `docs/13` + X:
evidence only; never imports the daily pipeline; `git status` clean at start; each push after `gh
run list` clean (the HX.5 push rebased cleanly over the evening cron commits `7631767`/`543d0bc`,
freeze→measure order preserved). zero launch-surface bytes; tomorrow's launch tree untouched.
1.
HX.4-D, the within-party decomposition (HX.4's registered publication-precondition, S32 r-j): freeze
`1783987` → measure `693d781`. verdict HELD.
The decomposition reproduces HX.4's cells (propublica maj 23,392 = D-maj 15,820 + R-maj
7,572; etc.) and shows the majority-persistence effect is carried entirely by the Democrats: D
coordinated phrases persist ~4–6× shorter in D-majority congresses (median active-days 10/44
propublica, 9/55 scraped), robust across opposite era-directions (D-majority is late in
propublica/early in scraped) so it is not an era artifact; Republicans are flat where powered
(propublica maj 7,572/min 962, r=−0.004, p=0.85), scraped-R underpowered (min n=136).
Frozen proceed-criterion fails condition 1 (powered contradiction: propublica·R) and condition 2 (no
powered R drop) → HELD.
HX.4's number stands as measured, but its implied symmetric institutional reading ("the minority
messages; the majority legislates," for *both* parties) is not supported → the card does not advance
(It is why CONFIRMED cards stay at 5, not the 6 the S32 line pended).
The asymmetric structure (D persistence is majority-sensitive; R is majority-invariant) is Art.
iv-permissible but would be a new hypothesis measured post-hoc on the same data. needs its own
registration; deliberately not run in-session.
Registration `data/reference/search/hx_4d-registration.json`.
2.
HX.5, opposition-vs-celebration reuse (S32 next-HX item, under the S4.2 placebo law): freeze
`16db1d8`(→rebased `f339785`) → measure `b80ecea`(→`29bf412`). verdict ARTIFACT.
A pre-freeze substrate audit (marginals only, no effect measured) killed two naive metrics:
phrase-level valence is empty (peak≥15 phrases almost never carry a valence token; R = 0 opposition
phrases in both lanes), and carry-rate against the peak≥15 oracle is boilerplate-invalid (measured
~92% carry base rate, the peak≥15 set is procedural-dominated, not a clean "talking points" list for
occurrence-level metrics, a banked caution).
Chosen metric = within-class distinctive reuse (size-matched `repeat_rate` of content 4–6-grams;
shared boilerplate cancels in the opp−cel difference).
3 of 4 (lane,party) cells show opposition reused more than celebration and significant (propublica D
+0.049 / R +0.135, scraped R +0.051; scraped D null). but the within-valence placebo (conA-vs-conB)
reproduces and exceeds the effect in every one (+0.14 to +0.22 > the live gap) → the metric is
driven by lexical-class homogeneity, not valence → ARTIFACT (the S4.2 placebo law doing its
job; pairs with S1.10).
A graveyard/methods-transparency result (docs/20), not a card.
Disclosed benign implementation deviation (registration JSON left pristine): the bootstrap used
numpy `default_rng(0)` instead of the frozen `random.Random(0)` because pure-Python resampling at
n≈50k is infeasibly slow (~2–3h); deterministic seed-0, preserves the frozen
metric/size-match(n=min)/placebo/B=500/verdict precisely, CI shifts only by ~3rd-decimal Monte-Carlo
noise (verified 0.138 vs 0.13825 on a fixture), recorded in the script +
`result.bootstrap_rng_deviation` + docs/13 (also two result-preserving fixes: an oom avoided by
hashing n-grams, and `repeat_rate` via the `Σ(df≥2)=Σ_c df(c)·[df(c)≥2]` numpy-bincount identity).
Registration `data/reference/search/hx_5-registration.json`.
Per S32, HX.3 (#143 chamber trap) and HX.6 (complex) were out of scope; HX.1 is network-blocked,
HX.7 source-blocked, they await a future registration wave.
No bus errand (both measurements complete, nothing blocked on Michael).

### 2026-07-20 (Session 32, Fable, same chat)

The launch-eve search session validated from the record + four rulings.
Program cards 4 → 5.
Validation (Art. xvi, not the worker's summary): all five rows check out. freeze-before-measure is
verifiable in git order (S5.2 `5cd27da`→`882f7d7`; HX.4 `bc4d0d1`→`423702d`); surface check = 15
files, all additive, all in sanctioned lanes (scripts/search/ + data/reference/search/ + docs/13;
zero launch-surface bytes); evidence tracked in-repo (the S18 lesson fixed); the S3.7 join audit
names its 2 failures (GA dual-runoff) at 99.9%; the 0.20 effect-size gate earned its keep (scraped·B
p=0.012 at ρ=−0.12 correctly suppressed, the S4.2 lesson institutionalized); HX.4's session resisted
running the decomposition post-hoc on the same data, the discipline holding under temptation.
One accepted implementation note: S3.7's MoV window-reduction was disclosed-not-registered
(rank-inert, fine). r-h: the worker's hold on HX.5/HX.3/HX.6 ratified, dedicated-session work, not
late-eve work. r-i: S5.2 APPROVED to the docs/20 shelf (It is its Fable/neutrality review) with
two publication riders:

1. the card's headline carries the operational definition.
"never followed by the same member sponsoring an on-topic bill within 180 days," a follow-through
metric, never a "Congress does nothing" claim, and prints the K-range (63.2/92.0/98.3/99.3);

2. the party comparative publishes in absolute pp with CIs (D 8.6% vs R 6.8%, +1.8pp), never
   relative framing.
Publication stays Michael's editorial act. r-j: HX.4's measurement stands as measured; the card
stays HELD pending the within-party decomposition, now a registered precondition (frozen gate,
separate commit, later session): the card proceeds only if each party's own persistence drops in its
majority congresses (both lanes where the ≥200/cell floor holds).
Framing rider at publication: lead with the measured rates; "the minority messages; the majority
legislates" is labeled interpretation (correlation-not-cause). r-k: S3.7 banked as the program's
second high-grade publishable null (pairs with S1.12; graveyard/methods shelf); HX.2/HX.8 are
methods-shelf descriptives, correctly not cards.
Next session (dedicated HX): register+run the HX.4 decomposition, then HX.5 under the S4.2 placebo
law (placebo against the exact headline statistic, S4.1 valence lexicons); HX.3/HX.6 out of scope.
Tuesday's launch order unchanged and unaffected.

### 2026-07-20 (Session 31, Fable, same chat as S29)

sessions 30/30b adjudicated, docs/23 §7.5 amendment 3 is the FINAL tuesday order.
All worker-raised decisions are ruled; nothing remains before the launch morning except running it.
r-d: S30's repair deviation ratified (restore-from-published-bytes was right three independent ways,
streak evidence, Art.
II, provenance; `repair_safe_manifest` is the standing repair semantics; never `--day` 07-12/07-18).
S30b's corrections-clobber fix, `DELIBERATELY_RELEASED` mechanism, and privacy-ruled og cards
ratified as built. r-e: 07-19 policy, daily-always is locked, so dispatch 07-19 iff count ≥1 (a thin
accurate Sunday beats a Wednesday degraded force-finalize; at 0 the skip is accurate), then always
dispatch 07-20 last (assemble-latest → the Monday reading; S30b proved the natural cron structurally
cannot reach 07-20). r-f: the `phrase_search_index` non-dict guard is Tuesday step 0, pre-authorized
(a known build-crash surface must not go live with its flag). r-g: the posting path stays frozen
through launch, collision-truncation + site dedup are Wednesday's first post-launch fixes; the
rare-case remedy is a manual in-app reply with the receipts link.
The go stays Michael's, given IN the Tuesday worker session at step 4.
Also noted: today's 12:00Z collect shows failure in `gh run list`, that is the S30-documented push
collision (fixed `93660f2`, `--autostash`); the ~12:42Z dead-man alert was that event, not a
pipeline fault; archive intact, evening pass rebuilds.
Tuesday prompt (new chat, model = Opus): "read claude.md and docs/23 §7.5, run the launch morning."
the launch-eve parallel lane (ruled, same session): tonight's grinding session runs the search, not
the build.
S5.2 is the designated item (§7.2.5: freeze the three companion registrations as a committed ledger
registration first, concern lexicon into the repo, 180-day window, on-topic match rule, then measure
at the confirmed 300/cell floor, then ledger the verdict; the p-hacking hole §4 names is closed by
freezing before measuring).
Rationale: Search work is the only lane with zero shared surface with tomorrow's launch morning
(scripts/search/ + X: + docs/13; never imports the daily pipeline). silence_board wiring is
explicitly not tonight's work (it edits the daily path on launch eve; its deadline is 08-03 with two
weeks of slack).
If S5.2 finishes clean, the next runnable docs/13 item that touches no daily surface (HX
registrations per docs/05 §3 qualify; docs/11 renders do not). post-launch build order (Wed 07-22
onward):

1. r-g posting fixes (collision-recovery truncation + site dedup, posting is live by then),

2. silence_board wiring dark by Mon 08-03 (r-b),

3. docs/11 shelf: 1.6 floor render + 1.10 memo-cadence,

4.
S3.7 whole-run when #177 lands,

5.
Deep Archive 108–112 shards / SD.8 (last, per yield order).
-  2026-07-20 (launch-eve Search lane, Opus, cont.): HX.2 per-topic script-proneness measured
  (descriptive, commit `11286d2`).
Index = coordinated peak≥15 phrases per 1k on-topic statements, per party/lane.
Each party's coordination portfolio differs and shifts across the 2021 seam: propublica D =
crime/energy/healthcare, R = abortion/israel_gaza/taxes; scraped D = guns/taxes/abortion, R =
immigration/veterans/elections, symmetric instrument, asymmetric portfolios (Art.
IV).
The cross-topic ranking is seed-breadth confounded (narrow seeds score higher mechanically) → the
clean signal is cross-party within a topic (seeds cancel): propublica healthcare D 8.9 vs R 4.5,
entitlements D 6.5 vs R 4.8.
Seed-proxy ⇒ C/V are lower bounds, comparative interpretation only.
A methods/transparency-shelf descriptive (docs/20), not a card.
`scripts/search/hx_2_topic_scriptproneness.py`; pushed after `gh run list` clean; zero launch
surface.
Remaining runnable HX: HX.5 (needs the S4.1 `_framing_lexicon` + a placebo per S4.2's law), HX.3
(#143 chamber trap), HX.6 (complex).
-  2026-07-20 (launch-eve Search lane, Opus, cont.): HX.4 phrase half-life × majority-status.
  registered (`bc4d0d1`, freeze before measure) then CONFIRM.
Minority-party coordinated talking points persist ~3× longer than the majority's (median active-days
maj/min = 14/41 propublica, 15/51.5 scraped; rank-biserial r=−0.258/−0.380, both p≪0.05, robust on
the calendar-span metric; frozen gate |r|≥0.10 ∧ p<0.05 ∧ same-direction-both-lanes all met).
"The minority messages; the majority legislates." Symmetric because of the design (House control
flips between parties).  disclosed confound: propublica's majority is party-collinear (R held
113–115), so the scraped lane, mixed D/R majority (117 D, 118–119 R), r=−0.380, is the critical
evidence that the effect is institutional, not partisan; a within-party decomposition is the flagged
publication-precondition, deliberately not run post-hoc in-session.
Candidate card pending Fable/neutrality review + Michael's editorial publication; confirmed-tier
cards 5→6 pending that review. `scripts/search/hx_4_halflife_majority.py` (reads
member_index+daily_series+chambers-control caches, no normalize); pushed `423702d` after `gh run
list` clean; zero launch surface.
Next runnable HX: HX.2 / HX.5.
-  2026-07-20 (launch-eve Search lane, Opus, cont.): HX registration-wave substrate audit (docs/05
  §3) + HX.8 measured (docs/13, commit `fc82262`).
Ran the mandated audit-substrate-against-disk step for all 8 HX: 6 runnable now with local data
(HX.2/3/4/5/6/8), HX.1 blocked-on-network (no persisted GDELT baseline, needs a live doc 2.0 query),
HX.7 blocked-on-source (no floor-calendar, as flagged), the runnable/blocked map for the October
registration wave, so nothing is specced against an imagined table.
HX.8 (prolific-office concentration + intensity-vs-reach; descriptive self-audit, floors
pre-declared MIN_STMTS=10/MIN_OFFICES=30, chambers never pooled #143, lanes never pooled L1,
denominators in view):

1. volume concentration is moderate + party-symmetric (top decile ~36% of statements / Gini ~0.5 in
   2013-20, falling to 0.17-0.25 share / 0.34-0.44 Gini post-2021 as volume spread more evenly);

2. intensity strongly predicts reach in every powered cell (Spearman ρ 0.55-0.91, all p≪1e-16), a
   prolific office is a coordination hub, not a loud self-repeater.
Methods/transparency-shelf descriptives, symmetric because of the design;
`scripts/search/hx_8_office_concentration.py` reads pre-built caches only.
Pushed after `gh run list` clean; zero launch surface.
Next runnable HX (per the audit): HX.2 / HX.4 / HX.5 (all local).
-  2026-07-20 (launch-eve Search lane, Opus, cont.): S5.2 the concern conversion rate, the
  S31-designated item. registered then measured. finding: ~92% of expressed congressional concern is
  never followed by the same member sponsoring an on-topic bill within 180 days (pooled at the
  pre-registered K=2 match, n=28,106 eligible, 95% CI ±0.3pp; non-conversion ranges 63%→92%→98%
  across K=1/2/3, the range is the accurate finding, headlined at K=2).
The p-hacking hole docs/12:457 named is closed by the freeze-before-measure protocol (docs/23
§7.2.5): the four companions, a 31-phrase directed concern lexicon, the 180-day window, the on-topic
rule (≥2 shared content tokens between the concern sentence and the bill's title+crs
policyArea+subjects), and the 300/cell floor + comparative gate, were frozen and committed
(`5cd27da`, `data/reference/search/s5_2-registration.json`) before the measurement (`882f7d7`), so
the freeze provably precedes the result in git history.
Floor/gate = Michael's §4 confirm; K=2 primary = his 2026-07-20 confirm (asked in-session).
All 11 cells powered (107,481 authored bills / 1,048 members, billstatus 113–119; 994 right-censored
past the 2026-07-15 latest bill, 11 no-topic, both excluded, reported).
Party gate passes: D 8.6% vs R 6.8% conversion (both still ~92% non-converting), an asymmetric
finding from a symmetric instrument (identical lexicon/match/threshold, party-blind; Art.
IV protected), robust in propublica-B + scraped-B.
Conservatism (all frozen+disclosed, all push non-conversion UP): authored sponsorship only
(cosponsorship excluded), exact-token match (no stemming), 180-day window.
A stark T1 rate-report card → enters the docs/20 shelf pending Fable/neutrality review + Michael's
editorial publication (publication is his act, never a session's); program confirmed-tier cards 4 →
5 pending that review. zero launch surface (scripts/search + docs/13 + the committed
registration/lexicon + X: evidence; never imports the daily pipeline); `git status` verified, both
commits pushed after `gh run list` clean.
Next docs/13 Search item (per S31): the next runnable item touching no daily surface.
HX registrations (docs/05 §3) qualify; silence_board wiring is explicitly not a Search item (it
edits the daily path; deadline Mon 08-03).
-  2026-07-20 (launch-eve Search lane, Opus): S31 post-launch item (4).
S3.7 the safe-seat vessel test. run early (because #177 closed → the House medsl file is now local)
and REFUTED. zero launch surface touched: only `docs/13` (verdict row), `scripts/search/` (2 scripts
+ result json), a committed `data/reference/search/mov-by-member.json`, and X: evidence, no
daily-pipeline import, no render, no FEATURES/workflow/`derived/days` write; `git status` verified =
those 5 files; pushed `4e29170` after `gh run list` confirmed no cron in flight.
Step 1: the audited medsl margin-of-victory table.
99.9% bioguide join (House 100.0% every cycle 2012–24; surname-disambiguated; independents
King/Sanders matched exact; the only 2 gaps = the GA 2020/21 dual-runoff, accurate).
Step 2: S3.7 run as registered, no knob/floor/rescope added (frozen: PEAK_FLOOR 15 /
MIN_STATEMENTS 10 / effect gate |ρ|≥0.20 / p<0.05 / ≥100 members per cell; the concordance built
read-only via `build.build_concordance(out_dir=None)` over lazily-normalized per-lane-half solo
Lane-1 statements, kept set = the committed `phrase_index` peak≥15, `peak`≡`peak_units` verified).
Verdict REFUTE, a member's seat safety neither frees nor assimilates their party voice: all four
House cells well-powered (n=399/510/226/422), every |ρ|≤0.12, all below the 0.20 effect-size gate
(scraped-B is significant at p=0.012 but ρ=−0.12, the effect-size gate doing its job against a
large-n triviality); the registered MoV-quintile artifact is flat in every cell.
Senate underpowered as pre-registered, the ProPublica/legacy lane carried 2 senators in 2013–16 (vs
494 House), so no Senate cell reaches ≥100; the within-chamber MoV-row filter also caught + dropped
83 corpus chamber-mislabels (senators the corpus tagged `House`), protecting the House ρ.
Program CONFIRMED tally unchanged (4); S3.7 exits the runnable-findings backlog → the next docs/13
Search item is S5.2 (its 300/cell floor freeze before measuring is the p-hacking guard, §7.2.5).
No bus errand, measurement complete, nothing blocked on Michael.

### 2026-07-20 (Session 30b, Opus)

launch-eve polish run, docs/23 §7.5 amendment 2 duties done, commit `eca9153` pushed.
396 tests green, verified green both dark and with all three launch flags flipped.
No launch acts: `POSTING_ENABLED` off, repo private, all FEATURES dark, nothing posted.
1.
Main finding.
Tuesday's natural cron cannot publish day 07-20.
Amendment 2's premise is FALSE AS written and Michael must know before he says go.
Today's 13:26Z assemble no-OPed: `2026-07-19 not ready (only 1 vs same-weekday median 5.5, 18% <
55%) and only 0d old — HOLD`. `readiness.select_target_day` walks oldest-first and returns on the
first non-final day; `product_day` is 07-20 at both Tuesday passes (11:30Z and 21:30Z), so 07-19 is
age 1 all day, under `MAX_WAIT_DAYS=2`.
Simulated across the full count range: 07-19 count 0–3 → no-op; count ≥4 → targets 07-19 (a
4-statement Sunday, which would make the launch homepage thinner than today's).
07-20 is unreachable in every branch, structurally, while an older non-final day sits in the window.
Remedy needs NO new code and is already sanctioned: `--day` bypasses the gate and `assemble.yml`
wires the dispatch input to it (the same path amendment 2(c) uses).
Verified: dispatching 07-20 sets `is_repair=False` → `assemble-latest.json` does repoint to 07-20,
what 2(c) needs.
No hole: 07-19 stays non-final and is re-examined (force-finalized degraded Wed if count ≥1,
costlessly skipped at 0); archive order is safe (`all_day_files` sorts by filename).  expected and
alarming-looking: a dispatch writes `unattended:False`, so `ops.unattended_streak` reads
`passes:False` right after.
That is not a gate failure. §1.4.1 already passed on the historical record (07-16/17/18, Art. xvi);
it gates on evidence already collected.
2.
The public corrections log was silently reset 3→0 BY production today. `corrections.json` held 3
entries; the live `methodology.html` said "Corrections to date: 0.
No published line has yet required a correction.", rendered by assemble `14af2f0`.
Cause (both workflows): `tar -xzf state.tar.gz -C .` extracts the tarball's `data/reference/` over
the git checkout, and 21 files there are tracked with git as their authority, corrections.json, the
Art. xiii privacy form list + allowlist, the nomenclature index.
The commit step stages only `data/derived`+`site/public`, so the rollback never shows in a diff, it
renders wrong and re-uploads itself, self-perpetuating.
On announce eve the site was denying its own error record; the latent privacy-form rollback is worse
(a stale allowlist silently weakens suppression).
Fixed with `git checkout -- data/reference` after the extract (tracked paths only, so the gitignored
roster cache still comes from the tarball).
Re-rendered: "Corrections to date: 3".
3.
The suite was red and would have gone red again on the flip.
(a) `test_tests_never_write_into_the_real_derived_tree` asserted a brief for the hardcoded day
`2026-07-20` never exists, production published that day today, so the canary went permanently red
for a calendrical reason on launch eve; re-pointed at `1999-01-04` (impossible: `STAGE1_EPOCH` is
2025-01-03).
(b) six tests asserted the shipped value of FEATURES flags, not the gating behaviour, every one
fails the instant a flag is deliberately flipped, so the launch commit itself would have reddened
the health gate and the fastest fix would have been deleting the gate tests.
Rewritten to force the flag and assert behaviour, + an explicit `DELIBERATELY_RELEASED` allowlist so
a release is a named reviewable act that still catches an accidental flip.
4. link cards shipped (duty b): the site emitted zero og: tags across all 291 pages.
Added og:type/site_name/title/description/url/image + width/height/alt, twitter:card, rel=canonical
in `site.page()`.
Privacy rule IS the design: og values come from `page()`'s own arguments and never from composite
prose, composites pass `privacy_correct_line()` which can WITHHOLD/RECOMPOSE under Art. xiii, and a
meta tag is a surface no audit scans; locked by an AST test (a substring grep would fire on the
comment explaining the rule) and mutation-verified. `path=` is hand-passed at 16 call sites so the
critical test checks og:url against each file's actual location, every page. `og.png` 1200×630 from
the house seismograph identity; `brand.py` no longer writes to a dead scratchpad path at import, is
`__main__`-guarded + repo-relative, and regeneration is byte-stable (verified: the avatars/banners
live on the three Bluesky profiles did not churn).
5. `phrase_search` verified, flip not taken (per amendment 2 the flip is Tuesday's act): 275 index
   rows / 275 pages, 0 broken links both directions, privacy filter applied, no new derived
   artifact.
The Tuesday flip is two lines: `config.FEATURES["phrase_search"]=True` (with
party_columns+owners_brief) and adding all three to `tests/test_wave0.DELIBERATELY_RELEASED`.
6.
Follow-ups recorded, not done: `site.phrase_search_index()` crashes the whole build on a non-dict
phrase JSON (the page loop guards, the index does not, matters once the flag is live);
`post_bluesky` returns `recovered=True` before posting replies on an rkey collision, leaving a
1-post thread with no receipts post; `post_bluesky.SITE` duplicates the new `config.SITE_URL`
(posting path deliberately frozen for launch). tuesday order, amended BY (1): after the 09:30Z
collect lands Monday's data, read the 11:30Z log for 07-19's real count and 07-20's completeness vs
the ~161 Monday baseline → if 07-19 count ≥1 and you want no gap, `gh workflow run assemble.yml -f
day=2026-07-19` first → then `gh workflow run assemble.yml -f day=2026-07-20` last (so
assemble-latest points at the Monday reading) → verify the homepage → on Michael's go:
POSTING_ENABLED → repo public → announce → flip party_columns+owners_brief+phrase_search (two lines)
→ re-dispatch per 2(c) if needed.

### 2026-07-20 (Session 30, Opus)

The monday repair is run, docs/23 §7.5 steps 1–3 done.
The P0 is closed, {07-12, 07-18} are restored, 386 tests green, commit `1543c0e` pushed.
NO launch acts: `POSTING_ENABLED` untouched, repo private, all 19 FEATURES dark, nothing posted.
Streak re-confirmed `passes:True` value:3 [07-16,07-17,07-18], no manifest touched.
1. the guard: `build_derived` wrote `days/{day}.json` as a full-object overwrite carrying
   `daily_lines: None`, so any run A pass landing on a published day deleted its composites.
   `util.day_is_final()` + one check at that write; `run_assemble._is_final` delegates to the same
   function so the readiness gate and the write guard can never disagree about which days are
   published, that disagreement is how a day got clobbered.
Scoped to `days/` only (discipline/coverage/phrases are the system's current state; the
per-phrase files are living adoption curves that would strand if frozen).
Back-compat is critical: only 4 of 9 published manifests carry a `final` field, so `m.get("final",
True)` is correct and `is True` would leave 5 of 10 days clobberable including 07-12, the day that
proves the bug (mutation-verified).
Fails closed on an unreadable manifest, an adversarial pass caught that the guard had introduced a
new crash surface in run A. `regen_derived --force` is the escape hatch;
`deterministic.run`/`alexandria.merge` never pass it (locked test). `alexandria.merge` was a second,
unfired instance of the same defect, closed for free.
2. the repair.
I deviated from §7.5's named mechanism, deliberately, And this needs michael's eye: `run_assemble
--day` executed literally would have failed the launch gate it is sequenced in front of.
Three measured reasons: (a) it rewrites `assemble-{day}.json`, recomputing `event`/`unattended` from
`GITHUB_EVENT_NAME`, a repair is never `schedule`, `unattended_streak` breaks on the first falsy
`unattended`, and 07-18 is the streak HEAD: simulated `passes:True → passes:False`, unrecoverable
until Wed 07-22, i.e. through launch morning; (b) local state ends 2026-07-09, so a local
re-assemble writes "We released 0 statements today." over days that released 11/12 and 5/3 (Art.
II); (c) it re-authors under FALSE provenance.
07-12's composite is `dry_run`/`P3:dry_run`/1.0 and the cloud would restamp it
`sonnet_direct`/`claude-sonnet-5`/1.1.
So the composites were restored from the exact published bytes (`af36b2a`→07-12, `fb9e447`→07-18) by
surgical key merge; whole-document canonical equality verified both days; deterministic halves
asserted identical, never rewritten.
Proof it is a restore not a regeneration: 07-12's published version carried NO
`duets`/`rejected_keys` and the restore does not synthesize them, while 07-18 gets both back.
`day/2026-07-18.html` re-renders byte-identical, the "stale orphan" was showing the pre-null content
all along.
07-09 not repaired (no committed version ever carried composites; manufacturing one would fabricate,
Art.
II), the archive now marks one day "phrases only".
3. §7.5's repair path itself amended (`repair_safe_manifest`, pure + mutation-verified):
   trigger-provenance (`event`, `unattended`, `run_id`, `forced_finalize`, `readiness`) preserved
   from the published manifest, repair recorded additively; `degraded` not preserved (it describes
   content, a repair that degrades should break the streak); `forced_finalize` IS preserved (the
   `--day` path hard-codes forced=False, so recomputing would launder a force-finalized day into a
   streak-eligible one); a field the original never carried is dropped, never invented (inventing
   `unattended` would manufacture streak evidence).
A repair no longer repoints `assemble-latest.json`, repairing 07-12 would have aimed the first live
post at a nine-day-stale day.
4.
Art. xvi record check: 07-16/17/18 each `event=schedule · unattended=True · degraded=False ·
final=True`, symmetry `degraded=false` (which lives in `derived/symmetry/{day}.json`, not the
assemble manifest), governor nominal, verifier passed/no-fallback both parties every day.
S28's Open check is resolved favourably: `concordance.json` + `awards.json` were both added by cloud
bot commit `0a66cea` and no other commit has ever touched either, production emits both every run,
so the 08-24/09-07 flip confidence now rests on production evidence.
Guard verified not to suppress them.
5. monday digest: `RED: streak, coverage`, both benign. streak red is a timing artifact (today's
   assemble had not run yet); coverage red is the genuine quiet 07-18 weekend (D 5/135, R 3/84).
   spend $0.058 mtd / $0.14 projected, verifier_drop 7.7%, degraded_days [], all green.
6. `scratchpad/` was never gitignored despite canon asserting it since Session 18: `git add -A`
   staged 21 files incl. the Art. xiii name-extraction tooling, onto a repo going PUBLIC tomorrow.
Now ignored.
7. found BY causing IT, the workflows' push-recovery path could never have worked.
My 12:26Z push landed mid-run (today's collect started 12:00Z, ~2.5h scheduler-delayed); its push
was rejected and the fallback died: `cannot pull with rebase: You have unstaged changes` (exit 128).
Both workflows leave files unstaged, so `git pull --rebase` always refuses, the path was unreachable
because of the design and had never once been exercised.
Fixed both with `--autostash`.
This matters for tomorrow: the launch morning commits `party_columns`+`owners_brief` while the
21:30Z pass is live.
Blast radius today: none permanent, the collect step and the state-persist step both succeeded (archive
intact), only the derived commit was lost and the 19:30Z pass rebuilds it; the guard was not
implicated (focus day was the fresh 07-20).
The dead-man fired correctly at ~12:42Z, that ntfy alert was this session's push, not a pipeline
fault.
8. the homepage moved 07-17 → 07-18 (the quiet Saturday).
Michael must know before Tuesday.
That is the accurate consequence of the fix: 07-18 is genuinely the newest lined day, and the 07-17
reading he ruled on was the P0's symptom.
It self-resolves when Tuesday's ~11:30Z assemble lands day 07-20, but today the 11:30Z assemble did
not run at all (scheduler), so that timing is not guaranteed; the launch-morning homepage check must
be made from the record, not assumed.
The §4 quiet-weekend concern is back, not cancelled. never run `run_assemble --day` on 07-12/07-18,
they are already repaired and it would regenerate, not restore.
Corrections-log entry filed (public).
Follow-ups (not blockers): 07-09 is the one published day the invariant does not cover (public page,
no assemble manifest → `regen_derived 2026-07-09` needs no `--force`); `sync_by_party` absent from
all 10 day JSONs so `party_columns` falls back everywhere and would render empty columns on 07-18;
canon correction. `coverage.json` 2 years / `discipline.json` 561 days are correct
(`STAGE1_EPOCH=2025-01-03`), not clobber damage.
Standing rule earned: never push to main while a cron is in flight (`gh run list`).

### 2026-07-20 (Session 29, Fable)

The three s28 findings ruled, docs/23 §7.5 (binding, delegation re-affirmed in-session).
And michael moved launch to tuesday 07-21 (editorial timing, not a gate pause: the announce lands on
the Monday reading, a full weekday page, instead of Sunday's quiet one, he ruled after confirming
the live homepage correctly shows 07-17, the P0's expected symptom).
Monday = the repair day (§7.5 steps 1–3 only, NO launch acts; the guard landing Monday also protects
the Monday reading itself from a later collect nulling it).
Tuesday = the launch morning (after the ~11:30Z assemble lands day 07-20: verify the homepage, then
on Michael's "go" → `POSTING_ENABLED` → repo public → announce → `party_columns`+`owners_brief`).
The "go" stays pending until Tuesday, the point of waiting is that he sees the page before the
announce points the world at it.
Rest of the schedule unmoved. amendment 2 (launch-eve scope, on Michael's ask): three additions, all
inside the one-day vet envelope.
(a) `phrase_search` joins the launch window (the direct navigability answer: 276 phrase pages, only
top-40 tables reach them; built+tested S13; a utility, not a content moment. `duet` keeps 08-17);
(b) link cards: the site emits zero og: meta (verified), every Bluesky share unfurls bare; Monday
adds og:title/description/url + static brand og:image served from site/public, locked test; (c)
first-post timing fix: with the go landing after the 11:30Z assemble, the composites' first threads
wouldn't post until 21:30Z, the announce would point at two silent accounts all day.
Tuesday brief now includes: after go+flips, re-dispatch `assemble.yml day=2026-07-20` (documented
repair path, idempotent posting) so the first threads land in the announce's morning window; the
11:30Z dry-run log is the final preview, eyeballed before the flip. `archive` stays dark for 08-03
(biggest content moment = the second attention spike; deepest-scrutiny surface shouldn't debut on
the loudest day).
NO embed/quote-post wiring on launch eve, house-account quote-posts are Michael's in-app act; member
quotes inside threads = post-launch (new surface, own verifier/privacy gates).
Monday prompt: "read claude.md and docs/23 §7.5, run the Monday repair + launch-eve polish." r-a
(#179 closed): the aca rider's operative rule stands on corrected facts, the measured behavior IS
the system working.
Neither party's ordinary framing tags (`affordable care act` 0.0049/1,820 docs · `the affordable
care act` 0.0008 · `obamacare` no row); only `the unaffordable care act` tags (1.0, hr6300, an
actual introduced bill).
Occurrence-not-phrase (docs/16): 99.5% of aca uses are message, so no tag; every "unaffordable" use
references an official title, so tag.
The asymmetry traces to the parties' own conduct, one caucus legislated its counter-brand, the
other's ("the big ugly bill", 0.000) never became a title.
One rule, both parties = an asymmetric finding from a symmetric instrument (Art. iv's protected
category, a better demonstration than the imaginary asymmetry the original rationale accepted).
07-27 flip re-authorized + riders: descriptive-citational chip copy only · Methodology's worked
example = the aca family · §9-5 bar extended (never claim "D vocabulary tags"). r-b: silence_board
dates hold behind a wiring deadline, boards accumulating dark in production by Mon 08-03 or the
08-10 flip slips week-by-week; `awards` (08-24) ships whole-or-slips (The Void live-fed at flip;
UNAVAILABLE is a degradation state, not a launch state).
Opus work, no errand. r-c: the daily_lines nulling is a P0, the §7.3 health gate's first catch is
US, before the first flip; that goes in the methods story. invariant ordered + locked test: a
`final:True` day is immutable to run A; the only write path to a published day is `run_assemble
--day` (repair).
Evidence correction to S28: repairs = {07-12, 07-18}.
07-12 proven (af36b2a carried 2 composites → collect-07-14 6459640 carries 0); 07-18 proven
(0a66cea, −85 lines); 07-09 was never damaged, no committed version of its file ever carried
daily_lines (verified across its full history); it is an accurate phrases-only backfill day, and
repairing it would fabricate (Art.
II).
Never unlink a public day page.
Launch-morning order (docs/23 §7.5):

1. guard + 2 repairs + suite + site coherent →

2.
Art.-xvi record check of the morning cloud commits incl. whether concordance.json/awards.json landed
→

3.
Monday digest green →

4. on Michael's "go": POSTING_ENABLED → repo public → announce (recommended 4-post affirmed,
   verbatim, confirm=POST) → flip party_columns + owners_brief →

5. any failure: ntfy, slip day-by-day.
The delegation does not consume §7.4.2, the first public words get a human eye by design.
Monday worker prompt: "read claude.md and docs/23 §7.5, run the Monday repair." Tuesday worker
prompt: "read claude.md and docs/23 §7.5, run the launch morning."

### 2026-07-19 (Session 28, Opus)

The pre-launch duties are run, docs/23 §7.3's worker list is done; launch is ready pending Michael's
one "go".
Nothing flipped, nothing posted, all FEATURES dark, `POSTING_ENABLED` off, streak `passes:True`
re-confirmed at close.
370 tests green.
Commit `fc8f80f`.
1. day navigation fixed, the day pages were permanent and unreachable: `index.html` linked to zero
   of them (the `is_today` branch swapped prev/next for a phrases link), so the prev/next chain had
   no entry point and ten days of published record were reachable only by typing a URL.
Nav gains Days; new `/day/index.html` archive (newest first, by month, phrases-only days marked not
dropped); the homepage links the previous day + the archive.
Built from the same `rendered` list the pages come from, so it can't list a 404 or omit a live page.
`tests/test_day_nav.py` locks that both directions, plus "no FEATURES flag" (gating navigation to
already-public pages would re-orphan every day page).
2. the announce path wired. `pipeline/announce.py` + a `workflow_dispatch`-only `announce.yml`,
   reusing the Session-8d live-smoke-tested at-Proto primitives.
Gates failure tested alone: no `--confirm` ⇒ dry run · `POSTING_ENABLED` off holds even with
`--confirm` + real creds · missing creds hold · absent variable reads off.
The approved text never lives in-repo (it is the dispatch input, so pasting IS approving); `---`
lines are author-chosen post boundaries and an over-length authored post is refused, never silently
re-split; `verbatim_ok()` locks word-for-word reconstruction; no automated-composite marker (that
marker labels the machine-distilled party voice, stamping human-approved copy would be a FALSE
label).
A locked test asserts no cron trigger ever appears.
3. announce DRAFT at `X:\onscript-data\drafts\ANNOUNCE-launch.md` (never in-repo): 4-post
   recommended thread + 2 alternatives, every char count measured through the live builder.
It corrects canon: "53 D on 'born in the united states'" is the Unison office-share numerator, a
different estimator, the page a reader lands on says 36, so the copy says 36.
4. flip audit, two schedule findings.  `nomenclature_tags` (07-27): §7.2.1's aca rationale is
   factually inverted.
Measured at the live threshold (0.8) via `nomenclature.tag()`: `affordable care act` 0.0049 → not
tagged · `the affordable care act` 0.0008 → not tagged · `obamacare` → not tagged · but
`unaffordable care act`/`the unaffordable care act` = 1.0 → tagged (hr6300).
The asymmetry runs opposite to the one the ruling accepted: neither party's ordinary framing tags,
and the only aca-family phrase that does is a Republican counter-brand. span may be working precisely
as designed, so this may need no code change, but the ratified rationale is backwards and it
authorizes the flip. #179 filed; blocks 07-27 only, not launch.  `silence_board` (08-10) is not a
one-commit flip. `silence.silence_board()` has NO caller anywhere and `data/derived/silence/` has
never been built; flipping renders nothing, and it cascades to The Void half of `awards` (08-24).
Both need a build session (future-Opus work, deliberately not a bus errand).
Pure one-line flips confirmed: `party_columns` (fallback verified on real days), `owners_brief`,
`archive`, `duet`/`phrase_search`/`authors_vessels`. `concordance.json`/`awards.json` absent locally
because local state (07-10/07-12) predates the Session-23/24 code, production builds them in-process
each run; a direct re-verify was abandoned, not completed (it re-parses the 3.08 GB ledger).
Confirm the next cloud run emits both before 08-24/09-07.
5. launch-timing note (Michael's call, unchanged): the newest day 07-18 (Sat) ingested 5 D / 3 R
   statements (vs 82/55 and 159/84 the two days prior) → zero synchronized phrases, accurate quiet
   composites.
The guard worked and `degraded=False` is correct, but a Mon 07-20 announce lands on a homepage
showing Sunday's quiet weekend day; the flagship convergence demo is a weekday phenomenon.
The day-nav fix softens it (a rich day is now one click away).
6.
Bus: #176 closed (packet ratified), #179 filed, Session-26 vtask pagination fix verified present.
7. found AT close (00:45Z). run A nulls `daily_lines` ON already-published (`final:True`) days.
   `collect 2026-07-19` (`0a66cea`) rewrote `days/2026-07-18.json` to `"daily_lines": null` (−85
   lines), deleting a published day's composites; the later assemble targeted 07-19 and never
   restored them.
Systemic: 3 of 10 published days are now nulled.
07-09 (19 phrase rows), 07-12 (14 rows, nulled by `collect 2026-07-14`), 07-18 (0 rows, tonight).
The "phrases only" days the new archive marks are not a natural category, they are this bug's scar
tissue.
Two live consequences: (a) a stale orphan page is public. `day/2026-07-18.html` still renders "We
released 5 statements today" with no backing data (`build_site` only writes, never unlinks, the
exact hazard `privacy.purge_derived` already names); (b) the homepage moved to 07-17 (Fri), since
"today" = most recent day with daily_lines, which incidentally cancels the §4 quiet-weekend
launch-timing concern (the landing page is now a 20-phrase weekday).
A defect improving the optics is not a reason to keep it. not fixed here, deliberately: unlinking
orphaned pages treats the symptom and would delete public pages the project treats as permanent; the
real fix is upstream (run A must not null a `final:True` day) plus repairing the 3 days via
`run_assemble.py --day <day>`, the documented gate-bypassing repair path.
It is the next worker's first item, ahead of the docs/11 shelf.
Launch impact: nothing mechanical (site coherent, no 404s, posting path untouched), but the announce
points at a site with one stale day page and two days missing composites.
Michael should know before he says go.
Next worker:

1. the daily_lines nulling fix + repair the 3 days,

2. wire `silence_board` before 08-10,

3. the docs/11 dark shelf.

### 2026-07-19 (Session 27, Fable)

The flip packet is ratified, docs/23 §7 is the binding launch + release schedule. go-live IS mon
2026-07-20, pending two Michael acts (#131 passwords + one "go" reply approving the announce
text).
Michael's gate rulings: #129 done · #110/#105 waived for launch (open post-launch) · #160/#161
sufficient (closed) · GitHub purge DEFERRED at his leisure.
All remaining reserved decisions were delegated to Fable and are made in §7.2: nomenclature riders
resolved (aca = cumulative index, tag-is-annotation; NO quiet-day floor; §9-5 framing bar),
Concordance/Awards knobs ratified as measured, fold-vs-isolate = fold (P4 unblocked), S5.2 floor =
300 CONFIRMED (companions freeze in the ledger before measurement). §7.3 is the standing conditional
release schedule: launch Mon 07-20 (+ party_columns + owners_brief) → nomenclature_tags 07-27 →
archive 08-03 → P1 ~08-05 → silence_board 08-10 → duet 08-17 → P2 ~08-19 → awards 08-24 →
authors_vessels + fall-lock 08-31 → concordance 09-07 → freeze ~10-12.
Every flip is health-gated (Monday digest green · no open P0 · clean audits · site current); any
failure pauses the schedule and escalates via ntfy; Michael holds a standing veto.
Worker-session pre-Mon duties (docs/23 §7.3): announce + P1/P2 drafts to `X:\onscript-data\drafts\`
(never in-repo) · fix the vtask pagination bug · prep each flip as a ready one-commit change · final
end-to-end dry-run.
Stale tasks #129/#145/#159/#160/#161 closed.
Next worker prompt: "read claude.md and docs/23 §7, run the pre-launch duties." After launch,
workers run the schedule + the docs/11 build queue + the docs/20 drip + HX registration waves as
capacity allows.

### 2026-07-19 (Session 26, Opus)

the flip packet delivered + two runnable findings.
No code, no flips, nothing published; 348 green at open and close.
Ran docs/22 (the flip-packet brief). `docs/23-FLIP-PACKET.md` (DRAFT.
Michael to ratify; commit `d31f447`, vtask #176): every reserved decision from Sessions 12–24 swept
exhaustively into one doc, three tiers.
Tier 1 launch acts (only these gate launch: #129/#110 status → #160/#161 privacy-history residuals
(+GitHub server-side purge) → real passwords/`POSTING_ENABLED`/public/announce; the 5 docs/16 §9
rulings dispositioned.
4 gate feature flips, not launch), Tier 2 feature flips (all built-dark, none launch-blocking; rec:
flip `party_columns`+`owners_brief`, schedule the rest as docs/20 moments, knobs listed), Tier 3
publication acts (S1.9/S2.9/Intensification, calendar-paced; fold-vs-isolate `page_html` a
precondition).
Packet also carries S5.2's floor pre-registration (§4, binomial-power, min-cell 300, awaiting
Michael's one-line confirm, not self-supplied) and flags #145/#159 stale-open (suppression live,
salt set). findings (docs/13 rows; commit `ffd52ea`): S1.12 Leadership Ignites REFUTED both lanes
(false block resolved, roster on disk; core-leadership offices first-say big ignitions at 0.82/0.89×
propublica, 1.61/0.95× scraped their statement share, never ≥3×, all cells powered, robust;
tie-inclusive day-0-cosayer variant 1.9–2.7× is the accurate nuance, still <3×; publishable null;
floors frozen before measuring, script `scripts/search/s1_12_leadership.py`).
S3.7 registered + BLOCKED.
Senate medsl is ungated CC0 (local), the House file is behind a required Dataverse guestbook (id
458) the "keyless CC0" check missed (`gbrecs=true` fails; the only path submits personal data, not
fabricated); errand #177 filed, S3.7 floors pre-registered now (member-level Spearman
within-chamber/within-lane, ≥100/cell power floor = why Senate-alone isn't run).
Two August drips drafted to `X:\onscript-data\drafts\` (P1 Self-Audit/S1.9, P2 Boogeyman/S2.9),
never in-repo.
Streak re-confirmed `passes:True` at open and close; all FEATURES dark, `POSTING_ENABLED` off.
Reserved (untouched): the packet IS the reserved list.
Michael rules it.
Next Opus: docs/11 dark shelf (1.6 floor render, 1.10 memo-cadence); when #177 lands, the whole S3.7
run.  tooling fix (global, not this repo): `vtask list`/dedupe silently truncated to the oldest 50
tasks (Vikunja caps `per_page`=50, no sort), the session-start ritual showed 10 open when there are
13, hiding the launch-blocking #161 and creating a dup (#178, closed).
Fixed `~/.claude/vtask/vtask.py:get_open_tasks` to paginate; every prior session on a >50-task
project read a truncated bus.

### 2026-07-19 (Session 25, Fable)

sessions 23–24 recovered + the flip-packet brief authored.
Two interrupted Opus sessions had completed 1.4 (Concordance) and 1.5 (Unison/Void), code, tests,
and their own canon entries, but died before committing; Fable re-verified (full suite 348 green,
observed not trusted) and committed the recovered work with dual attribution.
Build-order 6 is complete and on main.
With §1.4.1 passed, the constraint has moved from build to decisions: a dozen reserved
knobs/flags/framings are scattered across Sessions 12–24.
Next Opus session: `docs/22-FLIP-PACKET-BRIEF.md` (binding), start it with "read claude.md and run
the flip-packet brief." It assembles `docs/23-FLIP-PACKET.md` (DRAFT.
Michael ratifies: Tier 1 launch acts / Tier 2 feature flips / Tier 3 publication acts; Fable's
standing steer = launch minimal, Tier 1 + at most party_columns/nomenclature_tags, every other flip
a scheduled docs/20 content moment), then runs the runnable findings (S1.12 · S3.7-MoV · S5.2 after
its floor is confirmed, the p-hacking hole is not self-suppliable) and drafts the August pieces to
X:, never in-repo.
-  2026-07-19: §1.4.1 has passed, the unattended streak is 3/3, verified from the record (Art. xvi,
  not run status).
Days 07-16, 07-17, 07-18 are each `event=schedule · unattended=True · degraded=False · final=True ·
symmetry.degraded=False` (the 07-19 cron landed the 07-18 day);
`ops.unattended_streak('2026-07-19')` returns `passes=True`.
It is the S2→S3 readiness gate the whole daily pipeline existed to clear, three consecutive clean
unattended real runs incl. a weekend day.
The gate is cleared; the S3 launch acts remain Michael's reserved acts (real Bluesky app passwords →
flip `POSTING_ENABLED` → repo public → announce; #131/#132).
Nothing about It is a launch decision, it is the evidence that unblocks one.

### 2026-07-19 (Session 24, Opus)

build-order 6 complete.
1.5 The Unison + The Void (R2) built dark, 348 tests green.
The symmetric weekly awards that R2 substituted for the killed Ventriloquism Award ("most on-script
member" is dead: 318/538 tie at zero, and naming a "vessel" is a chamber/tenure/nomenclature + Art.
X confound).
Both awards are PHRASE-/TOPIC-level, never member-level.
Behind `FEATURES["awards"]` (the 1.5 slot / A9; default off, the flip is Michael's).
`build.build_awards` → `derived/awards.json` every run (from `deterministic.run`, wrapped
skip-and-log). the unison = each party's largest single-day office-share phrase over a trailing
7-day window (offices that used one exact phrase in a solo release ÷ offices that published any solo
release that day, numerator = ledger `members_{party}` ∩ the day's active-solo set, so share ∈
[0,1]); span-gated (a bill title never wins), privacy/boilerplate filtered, joint releases excluded,
both parties one rule; the numerator IS the coordination magnitude so no phrase-peak floor needed.
Reuses the flagship `collapse_and_rank` so near-dup fragments don't clutter (real-data finding:
"united states of" + "the united states of" were showing as two rows, fixed). the void = the
window's loudest silence, both directions, rolled up from the 1.2 absence-map boards; degrades
accurately to UNAVAILABLE when no scored board exists for the window (a gap is never a silence, the
state on real data today, since silence_board is dark). `UNISON_MIN_ACTIVE=20` measured, not
guessed: active-solo-offices/day is bimodal, normal weekdays 40–112 D / 24–77 R (median 47/36) vs a
thin-day cluster ≤17 (July 4th, weekends); 20 sits in the empty gap for both parties, excluding
holidays symmetrically (at floor 15 the D winner was July-4th commemoration on 17 offices while R's
4-of-10 fell below the bar, an asymmetric artifact).
The metric's real signal shows on a news day: 2026-06-30 "born in the united states" = 53/102 D =
52% office-share; a quiet week surfaces generic/commemorative language, which is accurate (no
blocklist, docs/16 anti-pattern).
Render `site.awards_body` written only when the flag flips; Methodology + nav gated; flag-off = zero
public bytes (locked tests: nav absent, `methodology_body()` byte-identical).
Validated end-to-end on real data (awards.json round-trips, render 16 KB, dark gating holds).
`tests/test_awards.py` (19 tests). reserved for Michael at flip (not self-authorized): the flip; the
`MIN_ACTIVE`(20)/`WINDOW_DAYS`(7)/`TOP_N`(5) defaults; the framing (is a thin-holiday commemoration
or a ~20% normal-day fragment worth headlining as "The Unison"?; does The Void ship before the
absence map is publicly live?); an optional content-floor on the winning phrase (deliberately not
added, the min-active floor + "descriptive overlap, not motive" banner are the accurate controls).
Build-order 6 (rulings-shaped 1.3/1.4/1.5) is done.
1.3 origination + R3 columns (S22) + 1.4 Concordance (S23) + 1.5 Unison/Void (this session), all
dark, span-gated, behind their flags.
Streak unchanged (the daily pipeline doesn't import the awards render; the 3/3 §1.4.1 pass stands).
next dark-shelf (docs/11): 1.6 floor render + coverage metric, 1.10 memo-cadence, 1.9 (gated on
`DATA_GOV_API_KEY`).

### 2026-07-19 (Session 23, Opus)

build-order 6 cont..
1.4 The Concordance (R4) built dark, 329 tests green.
The per-member on-script index (the discipline index is only per-party-per-day), behind
`FEATURES["concordance"]` (the 1.4 slot; the unused pre-ruling `the_script` key renamed to match
R4). `build.build_concordance` → `derived/concordance.json` every run (from `deterministic.run`,
skip-and-log so a dark feature can't crash run A): of a member's solo (non-joint) Lane-1 releases,
the share using a phrase their party genuinely converged on. span-gated (official names excluded per
the statement's congress via committed `is_nomenclature`), Art. xiii privacy + display-boilerplate
filtered, ≥3 receipts/named member, both parties, ranked within-party (a reference index, not the
#143/R2 leaderboard/Ventriloquism award). key finding, the metric saturates at ~1.00 for everyone
against the raw ledger (a real 45-day window = 41k phrases → 91% of members read ≥0.99; nearly every
release shares some 3-member-co-used gram, member names/titles, agency names, generic language), a
misleading Art.
IV artifact, the #143 confound family.
Fixed with Session 22's control: `CONCORDANCE_PEAK_FLOOR` (a phrase is "party script" only if it hit
≥floor members in one day). measured the named-member index distribution across floors:
`0→mean.99/91%sat · 10→.63 · 15→.32 (IQR.18–.43) · 20→.20 · 30→.04/64%zero(10 phrases)`; default 15
(best spread; = `ORIGINATION_PEAK_FLOOR`; disclosed/movable). `CONCORDANCE_MIN_STATEMENTS=10` naming
floor (no tied-at-zero swarm; below-floor disclosed in aggregate).
Render `site.concordance_body` written only when the flag flips (built-dark = absent from output);
Methodology gains a gated section; flag-off = zero public bytes (locked tests: nav link absent,
`methodology_body()` byte-identical). `tests/test_concordance.py` (14 tests). reserved for Michael
at flip (not self-authorized): the flip itself; the `PEAK_FLOOR`(15)/`MIN_STATEMENTS`(10) defaults;
the leaderboard-vs-reference framing (the dark render is a neutral within-party-sorted table + heavy
no-motive caveats, a "most on-script member" headline is a publication act).
Two metric defs matched to the existing discipline index, flagged for review: on-script counts a
phrase synced by either party (own-party-only = possible tightening) and counts it any time it's in
the kept set (not only its sync day). not built (its own session): 1.5 The Unison + The Void (R2).
Streak unchanged (the 3/3 §1.4.1 pass stands).

### 2026-07-19 (Session 22, Opus)

build-order 6 begins.
1.3 origination (R2) built dark, 310 tests green.
First increment of rulings-shaped 1.3/1.4/1.5 (docs/21 §3.2.
Opus implements to the rulings; the flip stays Michael's). `site._origination_line` replaces the
retired author leaderboard (#143 = tenure+chamber+nomenclature confound, "Chip Roy authored the save
Act"): a per-phrase origination claim only under three controls. span (a nomenclature phrase via
committed `is_nomenclature` gets NO authorship claim), the #143 coordination floor
(`ORIGINATION_PEAK_FLOOR=15`, else it's a chamber artifact), and born-coordinated (multiple day-0
sayers = no single author).
Behind `FEATURES["authors_vessels"]` (dark; flag-off = phrase page byte-identical, locked test,
nothing live changed, no re-render).
The live phrase page had made the raw "First said by {member}" claim for bill titles too, now
span-gated when the flag flips. not built (future increments): a dedicated origination surface /
phrases-index treatment, 1.4 The Concordance (R4: denominators every line, no predictive claim,
span-gated), 1.5 The Unison + The Void (R2). `tests/test_origination.py`.
R3 / #146 also built dark behind `FEATURES["party_columns"]`: the pooled `collapse_and_rank(k=20)`
makes the flagship table 88% D (measured 20 D / 0 R on 2026-07-15), a live Art.
IV artifact; the fix puts it in the view not the threshold. `build.top_synchronized_by_party` (each
party its own top-k, ranked within-party) + `site.party_columns_table` (two columns, N-of-caucus
denominator per row); `run_assemble` writes `day_json["sync_by_party"]` every day so the flip is
pure release; flag-off = current pooled `sync_table` byte-identical (locked test); historical days
fall back to the stored top-20 (bounded pre-flip limitation: a minority column can read empty).
`tests/test_party_columns.py`.
315 tests green. next: 1.4 Concordance (per-member on-script, new data layer) + 1.5.
Streak unchanged 2/3.

### 2026-07-19 (Session 22, Fable)

the external hypothesis backlog adjudicated and banked. `docs/05-HORIZON.md` §3.
Kept 8 registration-wave candidates (HX.1–HX.8, headlined by the gdelt-anchored script-formation
nulls, which dissolve the crisis-events.json disease by using the built silence-detector baseline as
the event anchor), the upstream-lane hypothesis set (banked for v3, with the unpriced
symmetric-instrument cost flagged), and two  historical acquisitions (Clinton-era CREC 1994+ probe;
Watergate bound-edition downgraded to medium, new parser, no mods).
Adjudicated out: Friday-diffusion variants (S4.4's corpse), pre-span member constructs (#143's
corpse), motive framing, social ingestion.
Most of its "prestige historical" list is already inside the crawled 2001–2026 CREC span, analysis,
not acquisition.
Nothing jumps the queue.
Also noted from Session 21's close: the §4b flip-block is satisfied (P0 fixed always-on, 19 findings
across 7/10 days corrected + logged) and the §4 rider passed with the findings sharpened (S1.1′
11.33→12.0×, S1.3′ 0.373→0.381 tag-stripped), the Aug/Sep drip gate is cleared; the Intensification
publication conditions (#174) are now fully met pending only Michael's editorial act.

### 2026-07-18 (Session 21, Opus)

the nomenclature wiring ran, docs/19 executed in full (incl.
Michael's mid-session second-pass `df6e2d6`), merged dark to main, 304 tests green.
Build-order step

5. is done. §2 wiring, all dark behind `FEATURES["nomenclature_tags"]` (default off; the flip is
   Michael's one commit): §2a measure `nomenclature_rate` per party in the nightly audit is
   unconditional (does not read the flag; denominator = the full sync set, not the top-20, so the
   103-D/15-R skew can't fake asymmetry); `thresholds_sha` folds the knob+index-version only when
   live. §2b `nomenclature.tag()` at render time in `sync_table` + `phrase_page_body` (tags copies;
   a `_nomenclature_chip` cites the official record). §2c `build_stats` annotates a bill-name key +
   `_compose_llm` appends a runtime voice clause (committed prompts byte-stable dark; `prompts_sha`
   discloses the clause when live). §3 acceptance all pass, flag-off = zero public bytes is a locked
   test; the verdicts re-derivation reproduced the spec anchors (sync 461,501, covered
   14,175). §4b the connective-cluster P0. fixed, always-on (a correctness fix, not the dark
   feature): `boilerplate.is_scaffold_key` (deterministic, party-blind key-admission gate: trailing
   function-word/possessive or attribution frame) + a key-span-gated family quorum in `verify`
   (`key_carrying_units` counts only families whose source carries the key, via `contains_gram`;
   `_citations` filters to the same set).
Both live 07-17 defect keys die; both flagships survive.
The audit (`scripts/audit_connective_keys.py`) found 19 inadmissible talking points across 7/10
published days, D 15 / R 4 (party-blind; skew tracks the caucus). systemic. `daily_line_panel` drops
them at render and re-derives the composite deterministically (the reviewer's P1: the stale Sonnet
prose would otherwise narrate the interlopers over "nothing cleared the threshold", an Art.
II fabricated silence; fixed on the privacy re-composition path, new "readmitted" state, accurate
banner, verified on real 07-17 D).
Receipts gain span-highlighting + per-test chips (req 3).
Corrections-log entry filed (req 4).
Second-pass (`df6e2d6`) folded in: stable rejection reason codes (`boilerplate.scaffold_reason` →
REJECT_ATTRIBUTION_FRAME / REJECT_INCOMPLETE_SYNTACTIC_SPAN) covering both directions, the audit
categorizes the backward view over published days (18 span / 1 attribution, rejected-candidates log)
and `run_assemble._reject_reason` emits the forward view into `day_json["rejected_keys"]` (Art. xiii
guard: never a private-name label); the receipt aggregate is a derived conjunction
(verified-or-UNAVAILABLE, no reduced-confidence middle); support-graph validity queued in docs/11 §4
(the free-text voice can't bind clauses to cluster ids, the render-time re-composition is the
interim "no proposition outlives its evidence" guarantee); the human sample audit of
admitted+rejected clusters folds into #129. §4 rider, all three exposed CONFIRMEDs survive
tag-stripping (S1.9 D>R 68% of weeks; S1.1′ ratio 11.33→12.0, S1.3′ drop 0.373→0.381, removing the
1.4% nomenclature phrases sharpened the intensification; not a bill-title artifact); clears the §4
gate on the Aug/Sep drip pieces.
Ledger row in docs/13. §4c: per-post ai-composite marker now on every post unit (was a live-post
gap).
Adversarial review confirmed the four hard invariants hold.
Reserved (not self-authorized, unchanged): the 5 spec-§9 rulings, the `nomenclature_tags` flip,
publication of any card, the S1.1′/S1.3′ REFUTED→CONFIRMED publication (Fable/neutrality).
Named follow-ups: scaffold-aware key selection (so a real cluster keeps a better key instead of
dying, the P2 breadth mitigation), per-member ingest-health flags, phrase-page/archive-fingerprint
tag surfaces, the §4c clause-ablation + observed-publishing-member + timestamp-labeling items.
Streak from the record: 2/3 (07-16, 07-17 clean unattended), earliest §1.4.1 pass Sat 07-19,
consistent with docs/19 §0. next (build order 6): rulings-shaped 1.3/1.4/1.5 (span-gated, behind
this merge).

### 2026-07-18 (Session 20 close, Fable)

continuity secured. `docs/21-CONTINUITY.md` authored (binding).
Fable may become unavailable; the succession is now on disk: Michael takes the ruling seat (he
always held it.
Fable only drafted), Opus drafts decision memos and draft-marked briefs but never self-authorizes
the reserved list, the October reversal re-registrations and the 1.3/1.4/1.5 shapes have explicit
no-Fable dispositions (docs/21 §3), and every binding doc executes as written without me.
The full pathway for the next Opus session is: claude.md → docs/19 (incl. §4b P0 + §4c riders) →
rider rows to docs/13 → then the post-merge queue (rulings-shaped 1.3/1.4/1.5, per R2/R3/R4 +
docs/21 §3.2).
Start it with "read claude.md and run the nomenclature wiring brief." Nothing critical lives outside
the repo.

### 2026-07-18 (Session 20 cont., Fable)

external review adjudicated, a P0 defect class confirmed on the live site (two instances reproduced;
historical extent unknown until the §4b all-days audit runs), docs/19 amended (§4b), fix blocks the
launch flip.
A ChatGPT critique flagged 07-17 D talking points whose receipts don't support the message;
reproduced from the day JSON: cluster keys `into the trump administration's` (Padilla+Goldman
Army-Corps investigation + Booker's unrelated flood bill) and `democratic colleagues in demanding
the` (Kelly+Rosen, the same fema joint letter, one document family. + Krishnamoorthi's unrelated
Blanche release).
The receipts are not fake, every citation contains its cluster key verbatim (that's why they
clustered; the verifier accurately verified it).
The defect: connective-frame/attribution-boilerplate cluster keys admit semantically incoherent
clusters, docs/16's insight wearing a third face (nomenclature · attribution frames · connective
scaffolding all manufacture non-message co-use).
Fix specified in docs/19 §4b (deterministic key-admission gate, joint-unit quorum check on the
citation path, exact-span receipt highlighting + per-test verifier chips, historical re-render +
corrections log), runs in the nomenclature wiring session, before the flip.
Rest of the critique: ~5 points independently re-derive standing rulings (lineage=R2,
denominators=R3, no-opaque-index=R4, boilerplate-out=docs/16, coverage disclosure=symmetry audit);
its "model-free is inconsistent" claim is FALSE post-#119 (about-page wording verified accurate);
its committee/leadership/caucus source recommendation adopted into v3 upstream-graph planning; its
floor-speech deprioritization misreads why CREC exists (instrument repair, not message-layer bet).

### 2026-07-18 (Session 20 cont., Fable)

#174 CONFIRMED by Michael in-session, the Intensification ruling is now binding (two-panel R6 framing · density caveat · docs/19 §4 rider · correlation labels).
And #157 was a FALSE block, closed: both medsl margin-of-victory datasets on Harvard Dataverse.
"U.S.
House 1976–2024" (doi:10.7910/DVN/IG0UN2, v15 2026-03-09) and "U.S.
Senate statewide 1976–2024" (doi:10.7910/DVN/PEJ5QU, v8), are CC0 1.0 with `fileAccessRequest:
false`, verified via the Dataverse API 2026-07-18: no ToS click-through exists.
The S3.7 unblock is therefore a pure build act (keyless download + offline parse-and-commit to
`bioguide × cycle → margin`, the committee-names pattern), an Opus session does it whole; no human
errand.
Third instance of the elections.json disease inverted: this time the assumed blocker, not the
assumed table, was imaginary.

### 2026-07-18 (Session 20, Fable)

the intensification ruling + the wiring brief + the drip calendar.
The re-validation program (all 34) is closed; this session converts its output into publishable
direction.
Ruling on S1.1′/S1.3′ (CONFIRMED by Michael, see above): publishable as OnScript's 3rd/4th findings
under four conditions.
1. two-panel framing per R6: each lane its own panel with the system change labeled at
   2021-01-03; the claim is "confirmed acceleration within 2013-2020" + "no acceleration detectable
   within 2021-26", never a single joined "then it stopped" series (the stop-claim would cross the
   seam interpretively);

2. the density caveat (count-matched, not statement-density-matched) printed on the card;

3. the docs/19 §4 nomenclature robustness rider passes (bursts may be bill-title driven, the 11.3×
   must survive tag-stripping; S1.9's launch essay carries the same rider; S2.9 exempt);

4. correlation-not-cause labels. `docs/19-NOMENCLATURE-WIRING-BRIEF.md` authored (binding), next
   Opus session starts with "read claude.md and run the nomenclature wiring brief": rebase
   `wip/nomenclature`, wire tag() at three points (audit metric live; site display-time +
   pre-distill behind a default-off `nomenclature_tags` flag, the flip is Michael's), the §4 rider,
   adversarial review, merge dark. `docs/20-DRIP-CALENDAR.md` authored (operating plan), the accurate
   answer to "we don't have much": three shelves ≈ 20+ content moments over 12 months with zero new
   CONFIRMED needed (launch essays Aug, myth-busts Sep–Oct, freeze from mid-Oct, product carries
   November, methods flagship + graveyard annual Dec, euphemism series + CREC cross-confirms + live
   scotus season 2027).
Streak instrument read 0 this morning (consistent, evidentiary runs are the 07-17/18/19 crons;
earliest pass Sat 07-19).
No discrepancies.

### 2026-07-17 (Session 19, Opus)

the shard lanes (docs/18), the eleven blocked-on-shards items re-validated within lane; two new
CONFIRMED.
Per-lane alexandria shards built for 113-119 (`ALEX/lanes/`, merge() untouched); all 7 congresses
reconcile (records partition exact, 0 statement delta, 0 cross-lane id-dups, incl. c118/c119
where propublica is 0 records, the seam on record).
The eleven ran within each lane; zero false-positive flips across all 22 (11×2 lanes).
Headline: S1.1′/S1.3′ (the "Great Intensification") CONFIRM within the propublica lane, ignition
width collapsed 34d→3d (11.3×) and burst lifespan −37% through 2013-2020, both surviving the density
control, and are ARTIFACT/absent in the scraped lane (2021-26).
They were REFUTED across the seam only because the post-2021 plateau broke the monotone gate; lane
isolation, on docs/18-§5 pre-registered halves, made them confirmable.
Program CONFIRMED tally 2→4, pending Fable/neutrality review (REFUTED→CONFIRMED movements; disclose
the density caveat, count-matched, not statement-density-matched, on any card).
The rest stand: S1.1/S1.3 ARTIFACT in both lanes (sawtooth is a per-shard artifact,
seam-independent), S1.2/S1.5/S1.7/S1.8/S1.11 refuted-stand, S1.6/S1.4-proper accurately underpowered
in-lane.
Also fixed: a file-level cache corruption (raw byte under concurrent X: I/O) crashed the first run,
hardened the jsonl readers to skip+warn, propublica caches scanned clean so the CONFIRMEDs rest on
good data.
263 tests green.
Nothing published changed (the daily pipeline doesn't import alexandria). next (build-order 5):
nomenclature wiring.

### 2026-07-17 (Session 18, Opus)

the re-validation, the runnable half of the 34 re-measured within one lane; the seam overturned zero
runnable verdicts.
Both CONFIRMEDs survive: S2.9 is now twice-confirmed (CONFIRMED in propublica on its own split and
in scraped on its own split) and S1.9 re-affirmed (the 144 legacy 2021-01-03 records in congress 117
are a measured no-op.
"lane-clean because of the design" is really 99.6%).
S2.3's kill was not plumbing.
REFUTED in both lanes, well-powered in every cell (the ledger's proof-the-control-works holds).
Full S2 wave + S1.4 + S1.10 re-run within lanes; 7/8 S2 verdicts identical across lanes, only S2.7
moved (propublica-only confirm → reversal candidate, not a card); S1.4's "D copy-paste rose both
halves" sub-claim was the seam and does not survive; S1.10 ARTIFACT robust (placebo 7/7 after
dropping the seam-straddling 2020 cycle).
Code migrated (`wave_s2`/`wave_s1`/`wave_s4` lane-explicit; `text_features` rebuilt with lane tags),
re-validation scripts in tracked `scripts/search/`, ledger rows appended (`supersedes` named), 259
tests green.
Two canon corrections filed: `confirms_in_both_halves` is unreachable from production (waves
hand-roll `split_direction`, no lane guard → un-migrated sites fail silently); the
`scratchpad/adv_partymix` evidence is untracked. next (build order 4): the ~3GB alexandria shard
lane-tag rebuild, it is the only thing blocking the other 11 re-validations
(S1.1/1.1′/1.2/1.3/1.3′/1.5/1.6/1.7/1.8/1.11/1.4-proper), which were correctly not re-run on
lane-blind substrate.
Nothing published changed (the Search never touches the daily pipeline); the §1.4.1 streak is
unaffected.

### 2026-07-17 (Session 17, Fable)

outage fixed + history rewritten + Art. xvi ratified (constitution v1.1).
The daily pipeline was down 2026-07-16 22:29Z → 07-17 ~14:00Z: the #145 fail-closed privacy gate
shipped without its `PRIVACY_SALT` secret, every run died at import in 10-20s, and it was silent,
the in-process dead-man can't see a pre-`main()` crash.
Fixed: salt set (canary-verified), preflight secret check + workflow-level `if: failure()` dead-man
in both workflows.
The §1.4.1 streak restarts with tonight's crons; earliest accurate pass Sat 07-19 (dispatch repairs
don't count).
Art. xiii git-history rewrite executed (names → redaction labels in all history, 0 occurrences
remain, HEAD tree byte-identical, all refs force-pushed).
Pre-flip residuals on the bus: GitHub server-side purge (or repo recreate) + the raw-mirror/attorney
question.
Read `verifier_passed`/`fallback` from logs, never run status (Art. xvi).

S2, live Sonnet voice, dark week (ladder: `docs/07-OPERATIONS.md` §1).
S0→S1 gates passed (cloud dry-runs green 07-12/07-13).
The S2 "live voice" criterion is now genuinely met (Session 6b), but read the history: Correction
(Session 5, 2026-07-14): it was *not* met at the time.
The adversarial review found the LLM layer (Haiku extract + Sonnet voice) is built in
`pipeline/llm.py` but never wired into the pipeline, both real-mode branches fall back to
deterministic templates.
So the daily output is the live deterministic engine + a deterministic composite voice (now accurately
labeled `generator: deterministic`, disclosed on the site as "not a language model, deterministic
template"); the previously logged `sonnet_batch` / `$0.0072/day` was a mislabel + a cost projection,
not a live Sonnet run.
Update (Session 6b, 2026-07-14): the live Sonnet voice is now live. `LLM_VOICE_ENABLED=true`, first
run validated on 2026-07-13 (both parties `sonnet_direct`, verifier-clean, $0.0056/day ≈ $0.17/mo,
budget/governor nominal, cost ledger persisting at `data/derived/cost/`, receipts live, posting
still off).
Kill-switch: delete the repo variable → instant $0 deterministic.
Extraction stays deterministic.
Also fixed Session 6b: `[skip ci]` on the daily data commits was making Vercel skip the deploy (the
workflows are schedule-only, never push-triggered), removed, so the live site now auto-updates on
every data commit as intended.
The site is public at [onscript.news](https://onscript.news) (Vercel auto-deploy on every data commit).
All 7 Actions secrets set; $10 Console cap on.
Alexandria (25-yr ledger + 327 chapters), the analysis corpus (docs 08/09/10), and the citation
back-joins are done and pushed.
- The accounts have never posted (correct, dark week).
The hold is now the `POSTING_ENABLED` repo variable (default off), the reliable primary gate built
in Session 5, failure tested: no path posts when it is off, regardless of creds.
The single-space `BSKY_*_PASSWORD` secrets are only a secondary belt (a single space is truthy → at
launch replace with real app passwords; don't rely on the space).
The Session-4 day-selection bug is fixed (post reads the assemble manifest, not `collect-latest`).
`BSKY_RED_HANDLE` should read `red.onscript.news` (stale `.bsky.social` value is harmless while
posting is off).
Profiles are live (all three §7.3 accounts, 2026-07-14): `blue.`/`red.onscript.news` composites +
the apex `@onscript.news` house account (#70 done, handle verified, neutral house avatar/banner in
`site/brand/avatar-brand.png`/`banner-brand.png`); the composites follow only each other, the house
account is the parent for v2 awards / postmortems / the nightly symmetry audit.
All still silent (dark; posting wires to the house account in v2).
- Operating contract (2026-07-14): Michael reports completions in-session; anything he has not
  explicitly reported is not done.
Every session ends by updating this section; the Vikunja `onscript` project is the live human-task
ledger.
- Parallel-session protocol (2026-07-15, Fable ruling): multiple concurrent sessions are sanctioned
  (Search / articles / Deep Archive / launch) with one working tree = one writer, content/article
  forks work in their own git worktree or branch; build sessions keep the main tree; never `git add
  -A` blindly (another fork may have in-flight edits, stage only your own files); pull-rebase before
  every push.
Shared canon files (13-search-ledger, buildlog, this section) are append choke-points: only the
session that ran a measurement writes its ledger row.
Articles draw only from CONFIRMED cards + methods/graveyard material, reversal candidates need
re-pre-registration first, and no pre-2013 claims until the CREC lane passes SD.8 calibration
(docs/15).
Session-yield order when slots conflict: streak > launch > Search > articles-support > Deep Archive.
- Storage (machine-specific): raw corpus + engine state on X:\onscript-data\ via junctions;
  `derived|reference` in-repo.
- Worktrees (consolidated 2026-07-17, Session 17). one tree. `polispeak` = main, the only checkout.
  `polispeak-v2` and `polispeak-nom` are removed (v2's scratch evidence archived to
  `X:\onscript-data\evidence\polispeak-v2-scratch\`; the nomenclature work lives on branch
  `wip/nomenclature`, pushed, re-create a worktree for it only when its wiring session starts).
Merged remote branch `claude/friendly-bardeen-a6aa2d` deleted.  all commit SHAs changed twice.
2026-07-17 and again 2026-07-21.
The first `git filter-repo` rewrite (Art. xiii, Session 17) replaced two names with redaction labels
across all 164 commits.
The second (Session 38, 2026-07-21) is the exhaustive scrub S35 ordered: it rewrote 245 of 255
commits; HEAD tree byte-identical both times.
Every SHA cited in canon before 2026-07-21 is a pre-rewrite label.
Re-mapped anchors: `fdcda1f`→`c44579c`→`e54c90d`, `d816066`→`457f90e`→`be83b05`,
`ca3ca2c`→`1ff7668`, `6b1c8ce`→`af2ee4b`, `d7c93ac`→`b1ffcf6`, `d2d3a34`→`0222f2f`,
`a111469`→`1eeec8c`, `c63fd24`→`18d533f`.
Any stale clone must re-clone, never pull, pulling pre-rewrite local history onto the rewritten
remote re-imports the contamination.  the local `wip/nomenclature` branch (`fb6ac6a`) Still carries
the pre-rewrite contamination (16 carrier blobs, 178 commits never pushed; origin's
`wip/nomenclature` is clean at `920067d`).
It is local-only so nothing is exposed, but it must never be pushed as-is, its S21 work is already
merged into main (`pipeline/nomenclature.py` + `boilerplate.scaffold_reason` verified present), so
the disposition (delete vs rewrite-in-place) is Michael's call, deliberately not self-authorized.
Stage only your own files; pull-rebase before every push.
- Repo PUBLIC as of 2026-07-22 (Constitution xiv satisfied; flipped by Michael after the exhaustive
  Art. xiii history scrub (S38) + r-l redacted-view release assets verified zero (S40), the S3
  launch acts are complete).
-  the provenance seam, Main finding of 2026-07-16, and it invalidates the program's primary control
  (docs/13, Session 13b). `dwillis/congress-press` is a union OF three datasets keyed by the
  record-level `date_source` field: the `legacy` lane (a ProPublica import) runs 2001 → 2021-01-03
  and stops forever (the day the 117th was seated); the `scraper` lane starts ~2018 at 49 offices
  and accretes.
The "2021 coverage collapse" is not behavior, it is the union losing a dataset.
Both adversarial skeptics CONFIRMED (0/2 refuted; one re-derived every number straight from the 303
mirror files, bypassing the harness). split-halves has been comparing ProPublica to a scraper, not
two eras, half A ~95% legacy, half B ~100% scraper, across a 2.6× coverage change and a ~24-point
D:R lane effect with era HELD constant (2013-2020: legacy 1.176 vs scraper 0.937), and the corpus
has three lanes, not two: `page_html` (2,839 records) runs D:R 12.465 in half A, the most
party-skewed lane in the corpus, which a two-valued enum would silently mis-bucket. *(Corrected
2026-07-16, the original `1.538 vs 1.12 / 7.7-point` figure was taken from an agent's output without
reproduction and compared legacy-in-A against scraper-in-B, confounding era with lane: the very
confound the finding is about.
The conclusion stands and was understated.
See docs/13 correction.
Build L1 against the field's real 3-value domain.)*.
Every both-halves PASS survived a weaker test than advertised; every FAIL may be plumbing. including
S2.3, the reversal the ledger sells as proof the control works. all 34 verdicts need revisiting
(S2.3 first, then the only two CONFIRMED, S1.9/S2.9).
S4.7 (Jan 6) is a sign inversion: raw −69.9% = "muted congressional response to January 6"
(maximally quotable, publishable, FALSE) vs lane-isolated +75.5%; the drop is the import ending 3
days earlier.
Only the review gate stopped it.
Remedy = isolation, not normalization: `date_source` must become first-class (`harness.py:399-427`
drops it), enforced like the deep archive's genre-isolation law.
Measure nothing new until it lands.
- the search: waves S3 + S4 are zeros.
15 hypotheses, 0 findings, and the cause is planning, not the system.
9 of 15 blocked before measurement on reference tables docs/12 assumed into existence
(`elections.json` = 7 bare dates, killing S3.2/S3.7/S4.5, one table, four hypotheses;
`crisis-events.json` never existed; no retirement-date table; no historical committee membership).
34 tested / 2 CONFIRMED = 5.9%; the §0 projection of 22–28 CONFIRMED is arithmetically dead (needs
20 of the remaining 14), accurate ceiling 4–6, and the unit was the error: 8 real cards on disk (not
the "45+" an earlier note claimed, that counted candidates, and S4.1 lost its entire 20-ruling
phrase arm to a ~97% nomenclature audit).
Filed #154 for the Fable re-baseline (Opus must not rewrite a Fable phase doc).
The best artifact of both waves is a refutation: S4.4 killed the Friday Night Dump (0.85×/0.96× vs a
≥1.5× gate over 674,970 statements, positive control firing at 2.10×).
New protocol law from S4.2's 3/3 kill: the placebo must run against the exact statistic in the
headline.
But the substrate audit is good news: of 18 remaining, 8 runnable now, and two were FALSE blocks.
S1.12's leadership roster is on disk (mirrored 07-16, one day after S1 ran and found it null) and
S5's "the key never comes local" premise is obsolete (GovInfo billstatus 113-119 keyless + already
local, 332MB).
- running: the CREC 2009-2026 Extensions crawl (detached, keyless GovInfo, $0, zero Anthropic
  usage).
2013-2026 first, the calibration law makes that overlap the gate for SD.1-SD.6.
Pace ~4h.
Log `X:\onscript-data\crec\state\crawl-2009-2026.log`; `CRAWL-RUNNING.lock` names the owner.
`crec.py:217` overwrites `crawl-stats.json` with only the current run, the driver snapshots the
2001-2008 record first and merges at the end; crec.py itself untouched (other lane's file).
This crawl is also the seam's fix: CREC is the only symmetric record spanning 2021-01-03.
- The speaker-attribution gate is now live on the citation path (Session 14, Opus), verified no-op,
  nothing published changed, 228 tests green.
Session 13's "verbatim != attributable" find is closed for `run_assemble._citations`: a press
release is a multi-speaker document, so `verify.is_verbatim` passing does not mean the cited member
said it.
Audit reproduced: 103/103 live quotes clean; the whole `groundable` set 142/142 clean (statement ids
recomputed from upstream, so uncited statements join too), latent, never a live defect.
The Session-13 blocker was wrong and that unblocked it: `verify_talking_point` fixes the >=3-unit
quorum from `tp["statements"]` before `_citations` runs, so the gate cannot move a published number
because of the design; `quote=None` was already a live render state.
Hence demote the quote, never the citation, receipts never thin.
The hazard is real: 27.4% of releases carry a colleague's block (21.8% of all sentences),
near-symmetric D 27.6%/R 26.9%.
The gate over-flags (`continued Republican attacks` parses as "Republican" said, condemning a whole
release) and that bias was kept deliberately, demote-only fails safe, so an over-flag costs a
pull-quote while an under-flag publishes a colleague's words under this member's name; noise is
~1–4% and symmetric (D 4.22%/R 4.12%).
The obvious fix was measured and rejected as an Art.
IV trap: requiring a closing quote before a marker fails because scrapers drop quote marks
per-office (Davis's quote keeps its quote mark in `dondavis.house.gov`, loses it in
`fedorchak`/`fischbach`, where he is the colleague), so sensitivity would vary by whose
scraper ran, the same trap docs/16 rejected capitalization for.
Failure test is mutation-checked on real cross-party text (Fedorchak (R) republished Davis's (D)
quote). `distill.py`'s `groundable` is measured-clean but deliberately not wired, it feeds the live
Sonnet voice, so an over-flag changes published prose; its own session.
- v2 dark shelf.
4 of 10 features `built/verified/UNRELEASED`, 228 tests green, no public surface changed.
Every flag still False; the flip is Michael's act.
From Session 12 (Opus): 1.1 The Archive (era+month chapters, fingerprints, verifier-gated: 340 clean
/ 13 correctly excluded) · 1.2 Silence Detector + "Shouting Into the Void" (GDELT doc 2.0 keyless
baseline whose queries are built from the same taxonomy_v1 seeds as our corpus match, so a silence
claim is third-party reproducible; a gap is not a silence, a failed pull returns None → topic
excluded, verified live on a real 429; thin/one-party days score nothing; both directions ship on
one page or not at all) · 1.8 The Owner's Brief (five health numbers to ntfy Mondays, wired into run
B's both paths incl. the no-op return, skip-and-log).
From Session 13 (a parallel Opus session, commits b9bd3c5/8ed87a5/32e99b8): 1.7 The Duet + phrase
search (`pipeline/duet.py`, prebuilt client-side index; its review found "verbatim != attributable"
and moved the §5.1 lane-1-only guard *inside* `find_duets` rather than trusting its caller).
Remaining v2: 1.3/1.5 blocked on #143; 1.4 + 1.10 (The Script / memo-cadence) open; 1.6 floor.
CREC ingest already built in D1, needs render + coverage metric + Lane-2 machine-block tests; 1.9
gated on `DATA_GOV_API_KEY` via Actions dispatch.
- Two live findings from Session 12 that nobody was auditing for, both verified, both filed: (a)
  #145 URGENT/Art. xiii: apparent private-citizen names render as top synchronized phrases on the
  live site (`<private-individual-A>` 10 D, `<private-individual-B>` 8 D, and `the killing of
  <private-individual-A>` 3 D, i.e. victims in cases members are campaigning about).
The privacy floor is effectively unamendable and says "never private citizens… regardless of how
interesting".
The receipts hand-audit could not have caught this, the citations are all valid. docs/16 explicitly
does not fix person names.
(b) #146 Art.
IV: `collapse_and_rank` pools both parties, ranks by raw `day_peak`, truncates at 20, so the larger
caucus structurally fills the table: 118 D / 16 R = 88.1% D, and 100% D on two days.
The judges rate this as dwarfing the nomenclature contamination.
Any fix puts the denominator in the view, never the threshold (buildlog:608-614 already ruled
per-party threshold normalization an Art.
IV violation).
  *(The two names are redacted here and everywhere in this repo: the repo goes public at S3 and
Article xiii is unamendable, so the canon must describe the defect without being it.
The live gate matches them via salted hashes, see `pipeline/privacy.py`.)*
- #143.
1.3/1.5 are BLOCKED on a Fable/Michael ruling, correctly.
A fan-out reproduced the 10-findings numbers (Roy 31, Cruz 30, Thune 18, 37.8%
born-coordinated) and then asked what the phrases *are*: Roy's "31 solo-launched" is 10 distinct
ideas, 4 of them windows of the save Act's title.
The feature would have published "Chip Roy authored the save Act", he was first in our press corpus
to type the name of a bill he sponsored.
Also measured: `peak_units>=15` is not a knob but the confound control (at peak≥2 the top 12 authors
are 12/12 Democrats and all 12 senators, the naive headline is "Authors are Democrats, Vessels are
Republicans", a pure chamber artifact), yet it lives only as an incidental default at
`search/harness.py:129`; 59% of members (318/538) have solo==0, so 1.5's Ventriloquism Award has 318
tied winners at zero; the #1 author flips Roy→Cruz between floor 15 and 20.

Fable rulings 2026-07-16 (Session 13c, all Michael-confirmed, implementing sessions execute, never
re-litigate): R1 docs/12 A3+L1-L4 (cards not CONFIRMEDs; lane isolation binding; 34 pre-seam
verdicts pending within-lane re-validation, S2.3 then S1.9/S2.9); R2 #143 author-construct dead ->
origination pages (span-gated), author leaderboard dropped, Ventriloquism Award killed -> The Unison
+ The Void; R3 #146 per-party side-by-side columns with N-of-caucus on every row, SYNC_MIN
untouched; R4 The Script = the concordance (denominators on every line, no predictive claim,
span-gated); R5 #145 immediate manual suppression at display + corrections-log disclosure,
principled gate as its own reviewed item.
Next opus session's first act; R6 no raw-volume comparative ever crosses the 2021-01-03 provenance
seam (Jan 6 sign inversion is the standing proof); #119 Haiku extraction retired permanently (§13
closed); launch-flip evidence = `ops.unattended_streak()` passes:True, never run status.
Build order:

1. #145 suppression deploy. done (`c44579c`, pre-rewrite `fdcda1f`).
2.
L1 lane isolation. done (Session 16, `pipeline/search/provenance.py`; 255 tests green; verified on
all 688,820 lane-tagged records).
3. the 34 re-validations. the runnable half done (Session 18, docs/13 "re-validation. within-lane";
   259 tests): the seam overturned zero runnable verdicts.
Both CONFIRMEDs survive.
S2.9 now twice-confirmed (per-lane on each lane's own split), S1.9 re-affirmed (the 144 legacy
2021-01-03 records are a measured no-op).
S2.3's kill was not plumbing (REFUTED both lanes, well-powered).
S1.4/S1.10/full-S2-wave re-run within lanes; only S2.7 moved (propublica-only confirm → reversal
candidate, not a card).
The blocked-on-shards half (S1.1/1.1′/1.2/1.3/1.3′/1.5/1.6/1.7/1.8/1.11/1.4-proper) is not re-run,
it needs step (4).
4. shard-lanes brief (docs/18). done (Session 19): the eleven blocked-on-shards items re-validated
   within lane; per-lane shards built (all 7 congresses reconcile precisely, 0 statement delta, 0
   cross-lane dups). two new CONFIRMED.
S1.1′/S1.3′ (the "Great Intensification": ignition width 34d→3d/11.3×, lifespan −37%) CONFIRM within
the propublica lane (2013-2020, density-survives) and are ARTIFACT/absent in scraped.
REFUTED across the seam only because the post-2021 plateau broke the monotone gate; lane isolation
made them confirmable.
Zero false-positive flips across all 22 (11×2).
Program CONFIRMED 2→4 pending Fable/neutrality review (REFUTED→CONFIRMED movements on docs/18-§5
pre-registered halves; density-caveat = count-matched not statement-density-matched, disclose on any
card).
5. next: nomenclature wiring, brief authored, `docs/19-NOMENCLATURE-WIRING-BRIEF.md` (Fable 07-18,
   binding).
Start the Opus session with "read claude.md and run the nomenclature wiring brief." Scope: rebase
`wip/nomenclature` onto main; wire tag() at three points (nomenclature_rate audit metric live
immediately; site display-time + daily pre-distill behind a default-off `nomenclature_tags` FEATURES
flag, the flip is Michael's); the §4 robustness rider re-runs S1.9/S1.1′/S1.3′ on tag-stripped
substrate and gates the Aug/Sep drip pieces; adversarial review; merge dark. → then rulings-shaped
1.3/1.4/1.5 (span-gated, behind the merge).
  - Two Session-18 findings against canon (docs/13/17): (a) `metrics.confirms_in_both_halves`, the
    L1 CONFIRM gate, is unreachable from production; every wave hand-rolls both-halves via
    `M.split_direction` (no lane guard), so an un-migrated wave site fails silently, not loudly.
The S2 + runnable-S1 sites are now migrated to `load_rows(lane)`/explicit halves; blocked-on-shards
sites are still un-migrated.
(b) The `scratchpad/adv_partymix_pass1-5.py` evidence cited above is untracked (scratchpad is
gitignored → gone on re-clone); Session 18's re-validation scripts live in tracked
`scripts/search/`.

 Four amendments to the seam bullet above, from the L1 build (Session 16, buildlog; evidence
`scratchpad/adv_partymix_pass1-5.py`, re-runnable).
The 13b session's correction landed independently and its three-lane / 1.176-vs-0.937 substance is
right, these are the residue:
1.
"~24-point D:R lane effect" is a unit error, it is +5.67 points. `1.176 − 0.937 = 0.239` is a
difference of *ratios*; canon's original "7.7-point" was a difference of D-share, and on that same
scale the same-era (2013-2020) lane gap is +5.67pt (legacy 54.05% D vs scraper 48.38% D).
Robust: +5.32pt office-matched (144 shared offices), +8.28pt year-standardized, +4.71pt with
`page_html` folded. *(My error, introduced in the L1 session's first report and propagated here, a
ratio gap quoted as percentage points.
State the estimator with the number: docs/12 L4.)*
2.
"the `scraper` lane starts ~2018 at 49 offices" is loose.
It starts 2009-01-06 and is merely tiny until ~2017.
A lane filter trusting "~2018" silently admits 727 pre-2013 scraper records that are ~100%
Republican (2009: D 0 / R 174).
The mirror image: a `legacy` filter does not buy 2001-2021 coverage.
99.67% of that lane is 2013-2020, and its pre-2013 tail is 1,594 records at 99.9% Democrat (D 1,592
/ R 2).
3. `date_source` dies in three places, not one. `harness.py:399-427` is fixed (Session 16).
Still open: `alexandria.load_congress_records` (`pipeline/alexandria.py:30-44`) → every
`ledger-N`/`discipline-N`/`coverage-N` shard is lane-blind, so every S1 phrase hypothesis reads
lane-blind substrate (fixing it needs a ~3GB shard rebuild, its own session); and `wave_s4._collect`
(`wave_s4.py:53-96`), a direct mirror read.
4. open ruling, fold vs isolate `page_html` (an implementer must not self-authorize it).
Folding it into `scraped`, the build's default, because it is the same *instrument*: `page_html` is
scraper-collected and merely date-parsed from the page body, moves the same-era gap +5.67pt →
+4.71pt.
Isolating it as a third lane makes the post-2021 corpus permanently "mixed"; filtering
`date_source=='scraper'` silently drops it.
The code supports both (`provenance.lane_of(by="instrument"|"source")`), so the ruling picks which
number publishes, not the architecture.
Fable/Michael to rule before any lane number is published.

Next gates (in order):

1.
S2 dark week (Michael, #62/#63): hand-audit 5 receipts/day across the live runs + the attorney hour;
first Monday 15-min ritual 2026-07-20.
2.
Sonnet voice live (#81, turned on 2026-07-14): `LLM_VOICE_ENABLED=true`; first run green
($0.0056/day).
Validating over the dark week, watch cost (~$0.006/day) + verifier pass + prose across a few runs;
the $9 code ceiling + $10 Console cap bound it.
Kill-switch = delete the repo variable → $0.
3.
Opus (standing): Wave-0 hardening is done (Session 5, posting day-fix, `POSTING_ENABLED` gate
failure tested, FEATURES registry, receipts, accurate banner + HIGH-1/2/3 + xss + idempotency fixes,
bot self-label, promoted analysis generators, About page; 55 tests green).
The Session-7 pre-launch punch list is done (2026-07-14, commit 54aa81a, copy fixes, P2/P3 v1.1
prompts, cluster-label gate + quote→cite binding, wiring polish; adversarially reviewed, 6 defects
fixed, deployed + verified live on 07-13; 75 tests green).
The bones are launch-strong.
Unattended cron greens. corrected 2026-07-16 (Session 13, measured from the run logs, not the run
status): the §1.4.1 streak is 0/3, not 3/3.
The 07-16 cron did not complete the gate, it broke it. #1 (07-14 run → day 07-13) and #2 (07-15 run
→ day 07-14) were genuinely clean (`verifier_passed=True fallback=False` both parties).
The 07-16 12:59Z run (→ day 07-15) published the apology stub for both parties
(`verifier_passed=False fallback=True`; "Some of our output could not be verified today"), it ran on
the pre-fix code, ~2h before the typography + P2 v1.2 fixes landed at 14:53Z.
The published day was then repaired by dispatch (day 07-15 is now `verifier_passed=True
fallback=False`, degraded=False), so the site is correct but the unattended streak reset to zero.
§1.4.1 is *"three consecutive unattended real runs (≥1 weekend day)"*, the first post-fix unattended
run is 07-17, so the earliest accurate pass is 07-19 (Sun), which conveniently satisfies the
weekend-day clause and lands before the 07-20 Monday ritual.
Lesson: an Actions `success` is not a green, every one of these runs exited 0 while publishing the
fallback.
Read `verifier_passed`/`fallback` from the log or `degraded` from the manifest; never count run
status.
The Session-8 critique adjudication (buildlog) reordered the queue.
Next, in order: (a) unattended greens #2/#3 (07-16, 07-17 crons); (b) the Session-8 pre-posting set
is done (Session 8b, commit f00e27a, atomicity, signed archive /posts.html, golden regression,
said→carried, denominators, inscriptions, speaker-sample; adversarially reviewed, 4 defects fixed,
site regenerated + deployed; 82 tests).
Both posting-launch blockers are now closed (Session 8c, commit 3d6bd60, 88 tests, posting still
off): partial-post duplication → root_uri persisted before replies + deterministic root rkey with
server-side collision recovery; auth-real atomic pre-flight → `createSession` per due party before
any post (bad password holds both).
A third silent-neutrality bug the review caught is also fixed (empty composite for one party →
atomic hold, not a near-empty one-sided post).
Residual pre-flip items: (A) live at-Proto smoke test. done (Session 8d, task #108 closed).
Michael supplied a throwaway account; `scratchpad/smoke_post.py` ran the live primitives live and
caught a launch-blocking bug: `app.bsky.feed.post` rejects a non-TID rkey, so the Session-8c
`onscript-<day>-<party>` rkey would have 400'd on the first real post.
Fixed (commit 9e387f7): `_root_rkey` now emits a valid deterministic TID (verified live,
past+present dates); recovery is probe-existence based (collision is 400-or-500 by pds).
13/13 live checks + 89 unit.
(B) asymmetric-post reconciliation for a hard-kill between the two posts. done (Session 8e, commit
be86eba): `_reconcile_prior()` scans all post manifests at the start of each run and fires the
dead-man once per unacknowledged asymmetric/partial prior day (alert-only, gated on POSTING_ENABLED,
corrupt-manifest-safe); adversarial review confirmed 6 invariants + 3 fixes.
94 tests.
The Opus pre-flip queue is now empty, nothing on the build side blocks the launch flip.
(d) nomenclature segregation, now the top of the build queue, and the common prerequisite for 1.3,
1.5, every "coordination" headline claim, and the CREC lane (docs/15 D1-A). spec:
`docs/16-NOMENCLATURE-SPEC.md` (Session 12, a 10-agent design fan-out; every critical claim verified
against the live 75,989-statement corpus). tagger built + green, not wired, not reviewed, not
merged, it lives on branch `wip/nomenclature` (worktree `../polispeak-nom`), 21/21 fixture + 233
suite.
Winner span: tag by official-name span containment against govinfo billstatus (keyless, 347MB
one-time, congresses 113–119) + a committee lane from congress-legislators; tag, never delete; every
tag cites a party-blind official record.
The insight that kills every obvious design: nomenclature is a property of the occurrence, not the
phrase. `the save act` is nomenclature in "reintroduced the save Act" and messaging in "the save Act
would gut Medicaid", so no dictionary/blacklist can separate them.
Capitalization was rejected as an Article IV violation: R press shops shout 54% more, so its
shouting-skip rule silently under-tags one party for stylebook reasons (an asymmetric *instrument*;
asymmetric *findings* stay always-allowed), and it tags the D counter-brand "the big ugly bill" at
0.908 while span protects it at 0.000.
Measured both directions: kills "21st century road to housing act"/"the one big beautiful bill
act"/appropriations titles (1.000); protects "the big ugly bill", "the save act would", "child tax
credit" (0.003 vs cap's 0.683 false positive), "cuts to medicaid", "birthright citizenship".
Ship display-time first (fixes every historical page, no 3GB ledger rebuild); must tag before the
LLM or the Sonnet voice launders nomenclature into fluent prose *and the verifier passes it* (the
members really did type it).
Per-member ingest-health flags in the nightly audit ride along.
Spec §9 carries 5 rulings an implementer must not self-authorize (#145 privacy, aca, #146 skew,
quiet-day floor, launch bar). state (Session 15, branch `wip/nomenclature`, not on main): reference
data done, govinfo billstatus congresses 113–119 (keyless, ~347MB raw mirrored to X:) + committee
lane from congress-legislators + `verdicts-119.json`; the corpus pass lands on the spec's
predictions (sync 461,501, exact; covered 14,175 vs 14,178 predicted).
Measured KILL/PROTECT both directions, incl. `the big ugly bill` protected at 0.000 and `national
security department` 0.946 via the committee lane.
Two traps a next session must not re-hit:

1. `build_verdicts` is a two-pass scan over 75,757 statements × 552 days, tens of minutes.
Run it backgrounded; an `exit 127` after one line of output is a tool timeout, not an oom (an
earlier session misread it as a crash and "diagnosed" innocent code).
2. `len(short_title) <= 20` is a FALSE premise.
Congress writes 30-token backronyms (`advancing critical connectivity expands service...` IS the
access broadband Act) and hres1225 registers a 22-token sentence under titleTypeCode 101 "Short
Title(s) as Introduced".
The code allowlist is the gate; length is not. remains: wire `tag()` at display time (before
distill, else the Sonnet voice launders nomenclature into fluent prose and the verifier passes it,
since the members really did type it), surface `nomenclature_rate` per party in the nightly audit,
adversarial review, then merge.
(e) citations backfill for historical days; (f) Archive/1.1 streaming ledger reader (may be
satisfied by the Search's S0 shard harness); (g) the search (`docs/12-SEARCH-PROGRAM.md`, Fable
Session 9), the standing Opus content program: 47 pre-registered hypotheses over the 25-year
archive, 5 waves, verdicts to `docs/13-SEARCH-LEDGER.md`; next session starts Wave S0 (inventory +
harness + failure-test metrics + reference tables).
Goal: ~22–28 CONFIRMED finding cards = 1–2 drip pieces/month for 1–2 years; (h) the deep archive
(`docs/15-DEEP-ARCHIVE-PROGRAM.md`, Fable Session 10), the historical expansion `docs/14` proved
feasible, as a parallel-safe program: the symmetric `source=crec` Congressional Record track
2001–2026 (Extensions-first), the LoC extraction probe (D2, a gate not a commitment),
DCinbox/academic cross-check lanes, all behind the 7-gate coverage audit + two binding laws (genre
isolation in code; the calibration law, no crec-only pre-2013 claim without 2013–2026 overlap
concordance, SD.8).
Waves D0–D4; zero Actions, zero daily-pipeline code paths, X:-only storage, last place in the
session-yield order (streak > launch > Search > Deep Archive); deep-annex hypotheses (SD.1–SD.7)
pre-registered there, verdicts to the same 13-search-ledger lane-tagged.
accurate sizing (15 §8): second-biggest lever for what OnScript *becomes* (true 25-year instrument,
twice-confirmed tier, H6/academic ambitions), near-irrelevant to this quarter's launch, sequenced
accordingly.
Wave D0 (the rails) is complete (Session 11, Opus): `pipeline/deep/` lane plumbing + the 7-gate
coverage audit (tested with failure fixtures; adversarial review caught + fixed 1 blocker. `audit_cross_era`
now enforces same-lane genre isolation. + 3 should-fixes) + CREC reference tables + the
hash-manifested mirror (Grimmer mirrored to X:); 126 tests green.
Acceptance refined the value prop: the accurate single-party gap is 2001–2008 (2009+ already
symmetric), so crec's unique fill is 2001–2008.
D1.a/b built + verified (Session 11 cont.): `pipeline/deep/crec.py` (sitemap enumerator · mods
structured-attribution parser · furniture stripper · deep-schema normalizer · resumable polite
crawler), locked by `tests/test_deep_crec.py` (130 tests green).
Proven on crec-2001-01-03: 41 Extensions, 97% attributed, day audit D=10/R=14 members, ratio 0.71,
PASS, symmetric where the press lane is 100% D.
D1.c/d verified on congress 107 (2001–2002): 11,867 symmetric Extensions statements →
schema-identical ledger shard (Search-reader-queryable) + per-year audit PASS (2001 D=211/R=208
ratio 0.99; 2002 D=209/R=211 ratio 0.99), two-party where the press lane is 100% D.
The D1.d audit caught + fixed a real date bug (`published_at` was the package id).
Weak-carrier confirmed (docs/15 §9 amendment D1-A): crec top phrases are procedural/bill-title
formulas, so CREC needs a heavy genre-boilerplate layer before phrase-coordination findings, the
procedural half is now built (`pipeline/deep/crec_boilerplate.py` + failure fixture, 138 tests;
validated on 107, all Committee-of-the-Whole furniture removed, sotu protected); the residuals
before a coordination card are inserted-bill-text/full-bill-title (= the separate
nomenclature-segregation item, needs the congress.gov corpus) + sub-gram collapse (existing layer).
crec's near-term strength is speaker-attribution analysis (SD.2 Voldemort/SD.6
tributes/floor-vs-press), boilerplate-robust.
2003–2008 crawling (background); 108–112 shards next; then 2009–2026 for SD.8 calibration.
(i) the `docs/11-BUILD-PROGRAM.md` queue.
Standing recommendation awaiting Michael's nod: retire Haiku extraction permanently (model-free
measurement path; §13 knob, buildlog Session 8).
Releases are never a build-session side effect.
4.
S2→S3 launch (deliberate, gameplan §9): real passwords + flip `POSTING_ENABLED` + repo public +
announce.
5.
The Build Program (`docs/11-BUILD-PROGRAM.md`), build-dark/release-by-gate: Opus builds the full
v2+v3 backlog to `built/verified/UNRELEASED` behind the FEATURES registry while the streak runs;
each release is one commit, Michael's act. v2 target Aug 10, v3 Oct 5.

## 2026-07-23: Session 45 (Fable). Release and rollout order

Outcome: docs/27-RELEASE-AND-ROLLOUT-ORDER.md (binding) now governs the path from the
local 17-commit stack to a verified deployed release and the calendar through the freeze.

Evidence: baseline re-verified by direct inspection before ruling. Suite 479 of 479 at
local HEAD. Live remote moved past the local cache (f8b77e4 to 6871440), so a rebase
precedes any push. Live site confirmed still pre-stabilization: About denies posting
while posts.html lists two days of posts; a phrase page still shows a 2013 date and a
bare bioguide identifier. Voice rewrite verified compliant except one plain-prose U+2014
in the docs/06 Article XIV title line and the missing exception list required by
docs/25 section 5 gate 2.

Decisions: release sequence R0 to R8 (R0 voice fix and exception list, R1 rebase, R2
stabilization push, R3 production exercise with live-surface checks, R4 wave 2 push,
R5 voice push after #197, R6 two green days, R7 nomenclature flip, R8 rollout).
Freeze ruling: the constitution governs, Oct 15 through Nov 10; the docs/23 Oct 12 row
survives as a quiet-period buffer; last flip Monday is Oct 5. Slip rule: a missed flip
moves one week and never stacks; the Aug 31 lock and freeze dates do not move.
Feature classifications and per-piece editorial gates are in docs/27 sections 5 and 6.
The HX.4 card stays unpublished while HX.4-D is HELD. Task #198 filed for the
silence-board wiring session (deadline Aug 3). The implementation agent's scope is R0
and R1 only; every push, flip, and publication stays with Michael.

Next action: implementation agent runs R0 and R1; Michael pushes the stabilization
prefix in a clean window (#195), then follows docs/27.

## 2026-07-24: Session 45 continued (Fable). The stack is deployed

Outcome: the entire local stack is pushed and the first production day exercised green.

Evidence: R2 (stabilization prefix, 3d9cadd) pushed 2026-07-23 ~17:40Z after independent
validation (479/0). The 20:34Z collect ran green in 61.5 minutes with the phrase-evidence
bootstrap inside budget and below-quorum omissions logged. The 22:3xZ assemble ran the
ruled step order including the same-run post-archive refresh. Live surface verified:
stale posting copy gone, account and repository links live, no pre-epoch dates or bare
bioguide identifiers, peak-day evidence rendering, search index clean of pre-epoch rows.
The claim-binding P0 (docs/28) was implemented (372a06e), adversarially reviewed, and
corrected for a label-unaware quote truncation that could break the streak (4cb2f1a);
suites 490/0 then 492/0 reproduced independently. After a clean rebase over the night's
two data commits, wave 2, the voice rewrite, both release orders, and the claim-binding
fix pushed as 10de6ad..377b638 at 01:30Z.

Decisions: pushing the P0 fix required pushing the validated wave-2 and voice segments
beneath it; ruled acceptable because each segment carried its own completed validation
and the alternative left uneditable wrong claims posting daily. Michael delegated the
push acts for this arc; flips and publications remain his.

Next action: the ~11:30Z posting assemble proves the same-run archive and composes the
first bound claims. On green: acceptance table complete, #195 closes, the Monday
nomenclature gate is live again.

## 2026-07-24: Session 45 close (Fable). Acceptance complete

The 12:5xZ posting assemble proved the release. Commit 31d719c contains the day's post
manifest (both parties posted, real root URIs, no partials) and the posts.html listing
that same thread: the signed archive is now truthful in the same run. The new day page
publishes five verified claims with zero sub-full phrase chips: every quote appears in
every one of its receipts. The 2026-07-22 page renders its historical correction note.
feed.xml and sitemap.xml are live. Collect steady state is under the pre-release
baseline. The docs/27 section 3 acceptance table is complete; #195 and #197 are closed.
Remaining operator acts: the Monday nomenclature gate decision, #198 before Aug 3, and
the standing #105/#110.

## 2026-07-25: Session 46 (Opus). The first startup_failure, and the dead-man that could not fire

Outcome: day 2026-07-24 did not publish and no alert was sent. RUN B's 11:30Z pass was
dispatched 61 minutes late and concluded `startup_failure` at 12:33:55Z with zero jobs
created, so the `if: failure()` dead-man step inside the job never existed. First
startup_failure in the repository's run history. Michael found it by asking.

Evidence: run 30158114594 has an empty jobs list. RUN A had succeeded that morning,
committing 285301c at 11:53:49Z with `focus_day` 2026-07-24, `volume.today` 158 against a
trailing median of 174.5, and `degraded: false`. `assemble-latest.json` still read
2026-07-23, `POSTING_ENABLED` was true, and no `post-2026-07-24.json` exists. `assemble.yml`
is unchanged since b297c06 and had run green twice the day before, so the workflow file was
not at fault.

Decision: build the outermost liveness probe Article XVI already requires, as a separate
workflow rather than a step inside the pipelines. A probe sharing a process with the thing it
watches cannot report that process failing to start. `pipeline/watchdog.py` and
`.github/workflows/watchdog.yml` check run history and the committed manifests twice a day at
13:00Z and 23:00Z, in their own concurrency group, read-only and $0. Suite 492/0 before,
511/0 after, 19 new tests, no existing test changed. Replayed against real recorded state it
pages on the incident tick and stays silent on the healthy tick before it. Detection latency
goes from unbounded to at most about 13 hours.

Residual risk, not covered: a probe inside Actions cannot see Actions failing to schedule the
probe. An external heartbeat closes it, needs an external account and a new secret, and is
filed for Michael.

Next action: the 21:30Z pass should recover 2026-07-24 on its own through the readiness gate,
which takes the oldest not-yet-final day, so the series keeps no hole. If it does not, P12 in
docs/07 covers the manual dispatch. The watchdog is committed locally and unpushed; it
releases under Michael's order like everything else.

## 2026-07-25: Session 47 (Fable). External review adjudicated; docs/29 is the binding work order

Michael supplied a 60-item external strategic review and asked for adjudication and a
Codex work order covering the actionable phases. The review's premises were verified
first: its four central failure claims match recorded incidents (docs/28 claim binding,
the restore rollback, the two privacy escapes, the pre-guard day mutations), which earned
it a full ruling rather than a dismissal.

Dispositions: the integrity core is accepted (occurrence and claim contract, publication
immutability, span privacy, adversarial fixtures, classification layer, document
families, surge statistics, status and static exports, gold-set harness, hardening),
organized as work packages W1 through W11. Rejected for this cycle: demoting the
composite voice and restructuring the party accounts (product identity, post-election
agenda). Deferred: public redaction records (dossier risk, attorney), family pages,
provenance graph, homepage redesign, dynamic API. Amended: concordance and discipline
flips now additionally gate on published W10 metrics; no other docs/27 date moves. The
unverified trademark claim joins the #105 attorney agenda and precedes the October
registration wave.

Reading of scope: review Phase 1 in full plus the machine-buildable part of Phase 2.
Annotation itself is human work; Codex delivers instrumentation. Phases 3 and 4 wait for
validated measurement and the other side of the freeze.

Next action: Michael reviews docs/29, then hands the Codex prompt to the worker. Release
of every package stays under docs/27 discipline. Operator acts are listed in docs/29
section 6.

## 2026-07-25: Session 48 (Fable). Codex W1-W11 delivery validated clean

The codex/w-packages branch delivers all eleven docs/29 packages: eleven ordered
commits plus the delivery packet, rooted at f99a507, main untouched, branch never
pushed. Validation was independent per Article XVI: evidence was rerun, not read.

Reproduced directly: the suite at 572/0 from 511/0 baseline; the W5 mutation harness
reporting 15 of 15 verifier checks load-bearing; W8 ranking determinism byte-identical;
the W11 clean-clone subset byte-identical across two runs; live prompts_sha equal to
the published symmetry audit, proving the W6 prompt candidates (P2 v1.4, P3 v1.2) are
dark. Checked structurally: no site/public or data/derived changes anywhere in the
branch; corrections.json gained schema fields and lost zero lines; config gained only
the provisional document-family knobs; zero added lines carry U+2014.

Four pre-existing tests were modified. All four were examined and all four follow
behavior the work order changed: three encoded the superseded assumption that
nomenclature stays message-eligible (W6 replaces it; the wave0 fixture phrase was
itself a bill title), and test_public_archive.py now asserts the stricter RUN B to
RUN C ordering. The docs/28 tests are unmodified. The packet disclosed each edit.

Production-behavior notes for the release act: merging and pushing activates the RUN C
posting split immediately (workflow_run fires on default-branch workflows only).
post.yml uses the existing repo secrets; no environment migration is required first.
Full credential isolation would need a GitHub environment, an optional operator
follow-up, since repo secrets remain technically visible to all workflows. The
assemble workflow was renamed to "RUN B assemble" for the workflow_run reference; the
watchdog is unaffected because it keys workflows by file path. The posting step keeps
the pre-existing skip-and-log posture, byte-compared against the old assemble. The
status page reports corrections_count as unknown until the first post-merge RUN B
writes the additive field, as the packet disclosed.

Verdict: the delivery is accepted. Merge to main and the push are Michael's acts. The
first post-merge day should be watched through one full cron cycle: RUN A, RUN B, the
workflow_run handoff to RUN C, and the 13:00Z watchdog tick.

## 2026-07-26: Session 49 (Fable). Hotfix aftermath recorded; second review adjudicated; docs/33 is the X work order

Morning outage, recorded: the first post-W3 production cycle failed at restore. Both
runs died on "archive conflicts with repository authority: data/reference/
corrections.json" because every pre-W3 data-latest archive carries the tracked
reference tree and W3's conflict check raised on the schema-upgraded corrections file.
Self-deadlocking: the archive is only rebuilt by a run that gets past restore. RUN C
correctly declined to fire behind the failed assemble. Hotfix 9d3b73f (14:52 CT):
repository-authority files in archives are ignored loudly, never fatally; protection
was always the merge allowlist, which never wrote them; new archives carry only
runtime paths (roster.json is the sole runtime file under data/reference). Suite
572/0; proven against the legacy archive shape before push. Validation lesson filed:
the W3 check was validated against fixtures, never against the actual production
archive; the transition case was foreseeable. The 15:27 CT collect is the first
post-fix production exercise.

Second external review adjudicated into docs/33 (binding). All five headline claims
verified in code before ruling: the surge baseline omits zero-occurrence days
(surges.py line 81); the classifier defaults unmatched phrases to message
(eligibility.py line 41); the on-script index is live on the homepage with mixed
units (0.7692 D, 0.8358 R on the committed snapshot), a v1 surface the R-29.2 dark
statement missed; thresholds_sha omits the live family knobs while hashing a knob
nothing references; the v1.4 prompts are dark by design and gain a shadow-replay
flip gate. Work packages X1 through X15 defined. Release gates A through D adopted
as the public-posture ladder. Composite stays the signature per R-29.1; the index
leaves the public surface until validated (R-33.1 amends R-29.2).

Next action: Michael runs the Codex session against docs/33; the recovery chain
(collect, assemble picking up 2026-07-25, first RUN C firing) proves tonight; Monday
nomenclature decision unchanged.

## 2026-07-26: Session 50 (Fable). Restore deadlock fixed and proven; the watchdog's first catch

Outcome: the first post-W3 cycle failed on both legs at restore (the pre-W3 data-latest
archive conflicts with the W3-upgraded corrections.json; the raise self-deadlocks
because only a successful run rebuilds the archive). Hotfix 9d3b73f: repository files
in archives are ignored loudly, never restored, never fatal; new archives carry only
runtime paths. Pushed 35 minutes before the evening dispatch. The evening cycle then
proved it in production: RUN A green with the IGNORED log line and 25 runtime files
merged, RUN B green with a correct Sunday HOLD of 2026-07-25 (5 statements vs
same-weekday median 11), RUN C's first firing green (no new day, archive
authenticated, phrase pages refreshed). Full evidence in docs/04, Session 50.

The 14:25Z watchdog tick raised 2 alarms and paged on the morning failures: first real
catch, detection latency 1h46m against the prior day's 7h of silence.

Process notes: the S49 numbering belongs to Michael's second-review ruling (docs/33),
committed from a parallel session while this one ran. The X-package branch
(codex/x-packages) was active in the operator checkout during this session; a routine
`pull --rebase` here landed on that branch between two of its commits and rebased it
onto current main. It applied 5/5 clean and the worker continued, but it was an
uninvited touch of an active worker's branch; this record is the disclosure. The
session's docs commits were made from an isolated worktree to avoid a second touch.

Next action: 2026-07-25 publishes at the 09:30Z pass when the gate clears or
force-finalizes per MAX_WAIT_DAYS. The X1-X15 delivery validates under docs/33 gates
A-D when the worker finishes.

## 2026-07-27: Session 51 (Opus). Deep Archive completion: CREC 111/112/117-119, R-S50.1 3-lane substrate, SD.8 HELD

Ran in an isolated worktree `opus/deep-archive` off `origin/main` while the Codex X-worker held the
operator checkout on `codex/x-packages`; every edited file collision-checked clean against the worker's
branch. $0, deterministic, no publication act. Suite 572 -> 578 green.

Built the five remaining per-Congress CREC shards (111, 112, 117, 118, 119) exactly as 113-116; every
window passes symmetric two-party. 119's ongoing 2026 was 4 sitemap-days short, so the tail was crawled
first (+87 statements) and 119 built COMPLETE, not partial. The CREC E-lane now spans 107-119 (2001-2026).

Executed R-S50.1 (Fable ruling): the alexandria substrate lane domain is now THREE-valued on `date_source`
(legacy/scraper/page_html), page_html ISOLATED and never folded into scraper in a primary number; the
folded propublica/scraped view is a labelled robustness check only. Code done and suite-green
(`load_congress_records`/`lane_shard_path`/`wave_s4._collect` 3-lane; daily pipeline unaffected). The full
3-lane substrate was rebuilt for all 113-119 (~2.8h) and the R-S50.1 acceptance passes, the exact partition
legacy + scraper + page_html == combined for every congress (delta 0). Premise correction: the reads were
already 2-lane-aware at base (Session 19), so R-S50.1 was the 2->3-lane isolation, not a from-scratch fix.

Froze SD.8 (instrument concordance) before measuring, then ran it: the press-core president-naming
direction (S2.9, out-party names the president more) reproduces on the CREC Extensions instrument in only
8/14 years, era-split (2013-2020 6/8 but 2021-2026 2/6) -> **HELD**. The CREC lane is not calibrated for the
naming family, so pre-2013 naming claims do NOT advance to publication (the calibration law working; the
verdict is press-only, stated, and a publishable methods card). Delivered on the branch; the SD.8 verdict
is the decision Michael carries back.

## 2026-07-27: Session 52 (Fable). X delivery validated and merged; Deep Archive branch integrated

The Codex X delivery (X1-X15, branch codex/x-packages) validated clean: fifteen ordered
commits from exact base 085184e, suite 647/0 reproduced independently, zero forbidden-path
changes, zero pre-existing tests modified, prompt pins untouched, zero added em dashes,
seven deviations all disclosed and sound. The X7 restore drill caught real nondeterminism
(generated_at sampled per pass in awards.json and concordance.json) and repaired it with
production stamping unchanged; the repaired drill proved byte identity at production scale.
One validator fix at merge: the X7 migration-evidence tests coupled the committed record to
the live manifests tree, which broke on rebase over the 2026-07-27 data commits and would
have broken again at every future cycle. The committed evidence now validates as a pinned
canonical record of the 2026-07-24 migration cycle, and the live-tree test asserts a
complete cycle exists without pinning the day.

The Opus Deep Archive delivery (opus/deep-archive, Session 51) integrated cleanly on top:
CREC shards 111/112/117-119 built and audited, the R-S50.1 three-lane substrate complete
with exact-partition acceptance, SD.8 frozen then measured to HELD (CREC Extensions not
calibrated for the naming family; pre-2013 naming publication stays gated). Its footprint
was verified: site untouched, data/derived limited to the CREC audits and SD.8 result that
docs/15 requires committed. Combined suite 653/0. Merged fast-forward and pushed in one
stack.

Next: the first production cycle on the X code deploys the index removal, participation
measures, fail-closed classification, corrected surges, and status surfaces. The 07-25
force-finalize lands at the Tuesday morning pass. Remaining operator items ride docs/33
section 4 and tasks #105/#110/#198/#203/#204.

## 2026-07-27: Session 53 (Opus). The long-session build tranche: E1 (isolated-substrate S1 re-run), then E2/E3

Branch `opus/s1-tranche` from `6c9b0bd`, baseline 653/0. E1 completes the Session-51 carry-forward:
the eleven S1 hypotheses re-run on the R-S50.1 isolated three-lane substrate (legacy/scraper/page_html).
Freeze-before-measure (`f0c96e9`), then measured. Headline: **isolation changes no verdict.** `legacy`
reproduces the Session-19 propublica column byte-for-byte (shards SHA256-identical), so the pre-seam
isolation is a verified no-op and the two propublica-era CONFIRMEDs (S1.1'/S1.3') stand. `scraper` matches
scraped on ten of eleven; the one move (S1.3' ARTIFACT to REFUTED) is a normalize-version rebuild artifact,
not page_html: the Session-51 scraper shards use the newer W7/X9 document-family collapse the Session-19
scraped shards predate, and page_html contributes zero coordination phrases (ledger 1/congress, empty
peak>=15 member index). `page_html` standalone is UNDERPOWERED for all eleven. Zero false positives.

A power-gate fix (`faebf7f`) stops `s1_4_proper` OOMing at congress scale (the post-Session-19
document-family clustering on the full-corpus normalize); verdict-preserving. Flagged to the orchestrating
session: the R-S50.1 substrate mixes normalize instruments (legacy = old byte copy; scraper/page_html =
fresh new normalize), so isolated-vs-folded scraper comparisons are instrument-confounded, though the
page_html-isolation outcome is determined regardless. Full evidence: docs/04 Session 53, docs/13 "E1"
section, `data/derived/search/revalidate_s1_isolated.json`, `delivery/S1-packet.md`. Suite 662/0.

E2 (task #198): wired `silence.build_day_board` into the deterministic leg (build dark, skip-and-log,
before build_awards so The Void is live-fed), Lane-1 only for the party counts and GDELT held to a Lane-2
salience gate (Article III). The silence module/render/guards already existed; the gap was the missing
caller. The archive surface was already wired dark (render gated, ships off) and needed no change. +5
tests, suite 667/0. You wire; Michael flips.

E3 (dry prep, no GPU): Alexandria Stage 2's deterministic pass is done; the remaining piece is the optional
4080 embedding + local topic-tag layer for Archive exhibits. No embedding code exists, so E3 verified the
inputs and wrote the runbook. `scripts/deep/alexandria_stage2_verify.py` reports READY: press mirror 688,820
records (delta 0 vs every shard), 684,853 embeddable units; CREC E-lane 152,187 statements (the pre-2013
spine), ledgers 107-119 present; ~837,040 vectors total. `docs/34` is the runbook (model all-MiniLM-L6-v2,
lane contract, storage, non-interference); the embed/tag scripts are specified but not committed (torch
stack, untestable without the GPU). Starting the GPU run stays Michael's call. Session close: branch
opus/s1-tranche, six commits, suite 653 -> 667/0, never merged to main, $0, no flips/dispatch/posting.

## 2026-07-28: Session 54 (Fable). S1 tranche validated and merged

The Session 53 delivery (opus/s1-tranche, five commits) validated clean and merged
fast-forward: site untouched, derived additions limited to the docs/12 evidence
fingerprints, silence wiring exactly the ruled pattern (Lane 1 only, GDELT as a
salience gate never a denominator, skip-and-log, dark), zero added em dashes, flags
and prompt pins untouched, suite 667/0 reproduced independently.

Ruling on the E1 substrate flag: accepted as recorded. The isolated substrate mixes
normalize instruments (legacy copies the old propublica shards; scraper and page_html
were rebuilt on the newer W7/X9 collapse), so isolated-versus-folded scraper
comparisons are instrument-confounded. Within-lane verdicts stand; the S1.3-prime
move is recorded as a normalize-version artifact, not a page_html effect, and no
same-instrument rebuild is ordered because page_html provably contributes zero
coordination phrases. Any future cross-instrument comparison must rebuild both sides
on one normalize version first.

Task #198 is satisfied by the silence wiring pending Michael closing it. The
silence_board flip remains his, gated on boards accumulating dark through the 08-03
digest. The docs/34 runbook governs the optional 4080 embedding run.

## 2026-07-28: Session 55 (Fable). Annotation kit merged; third review adjudicated; docs/36 is the Y work order

The annotation-kit delivery (opus/annotation-kit, seven commits) validated clean and
merged: site and derived untouched beyond sealed sample manifests, zero added em
dashes, suite 702/0. The gold-set study can start the moment annotators are hired.

Third external review adjudicated into docs/36 after direct verification: the
instrument fingerprint registry is stale against its owning modules (v1/v2 recorded,
v2/v3 live) and is not inherited across artifacts; the withdrawn discipline metric
still sits in canonical day records at index 1.0 beside participation 0 of N; the
homepage said Today about a force-finalized three-day-old reading; two model calls
were paid to produce nulls; amber short-circuits red in overall status; the phrase
CSV surface_class column is blank; the legacy synchronized tables filter only
unknown. Ruled: work packages Y1 through Y10, a public correction for the
fingerprint defect, the registry-versus-authority invariant class (R-36.1, the
recurring failure shape across three rounds), state-aware temporal labels,
deterministic nulls with state-aware posting, and status precedence critical over
red over amber. R-29.1 stands: the composite remains the front door on days with
something to say; empty days stop pretending.

Next: the Y session runs on the merged base; validation under the standing loop;
the annotation pilot adjudicates the classifier questions Y10 documents.

## 2026-07-28: Session 56 (Fable). Governance hardening: docs/37 and Article XVII

The recurring failure patterns are now institutional, not episodic. docs/37 codifies
fifteen incident-named rule groups binding every implementation session; CLAUDE.md
carries the headline traps and the pointer; the constitution is amended to v1.2 adding
Article XVII (self-description integrity) under the Article XV process. Work orders
cite docs/37 from now on; validation checks deliveries against it. Detail in docs/04
Session 56.

## 2026-07-28: Session 57 (Fable). Y delivery validated and merged; watchdog privacy-gate outage fixed; annotation ruled

The Y delivery (opus/y-packages, eleven commits) validated clean: suite 774/0
reproduced independently after the added fix, both mutation harnesses 15 of 15,
site untouched, prompt pins untouched, corrections append proven pure-addition by
diff (zero removed lines, checkpoint monotonic at 6). One added em dash was ruled
allowed: a verbatim assertion that the legacy em-dash homepage title is absent,
protected as verbatim under docs/25 section 3.1. The Y10 dark-by-design decision
and the deferred pilot re-seal are accepted as disclosed. The push-scope
contradiction the session flagged was our defect; docs/37 rule 14 now requires a
work order to state push scope exactly once.

Production incident found and fixed during validation: the 15:14Z watchdog run
died at import because the instrument fingerprint made privacy a transitive
import of ops, and privacy established the Article XIII gate at import time. The
watchdog holds no salt by design; the pipeline ran unwatched and the watchdog's
own dead-man paged, which is how the outage surfaced. Fix on the merged stack:
the gate establishes on first use through _require_gate, every fail-closed branch
preserved including the canary mismatch, proven by salt-less subprocess tests
reproducing the CI runner exactly. This is docs/37 rule 4 in a new costume: a
fail-closed gate whose blast radius widened past its premise. The 11:32Z
cancelled collect is noted; the readiness gate recovers the day at the evening
pass.

Annotation ruling, amending docs/35 practice (implementation lands with the ops
session): Michael annotates the pilot as the single human rater, blind to
predicted class through the sealed bundles; a frozen-prompt model acts as second
rater for disagreement triage, labeled model-assisted and never counted as human
agreement; every resulting metric is labeled author-annotated, single human
rater, provisional; the bundles and labels publish openly with a standing
re-annotation invitation; Gate B remains unclaimed until independent replication,
which the published bundles enable at zero recruiting cost. Transparency is the
mechanism that replaces personnel independence, and the disclosure is total.

## 2026-07-28: Session 58 (Fable). Annotation ops merged; survivor sampling ruled

The annotation-ops delivery (opus/annotation-ops, six commits) validated clean and
merged: suite 814/0 reproduced independently, site and derived untouched, prompt pins
and flags untouched. All 66 added em dashes sit in the pilot bundle's rendered corpus
text, protected verbatim. The out-of-scope privacy.redact fix (the one gate-touching
call S57's lazy-gate work missed) is accepted; it is the same _require_gate path with
salt-less subprocess proof. The verify-versus-build seal asymmetry fix is accepted as
essential: a kit nobody can verify is not sealed.

Ruling on the survivor sampling question the session correctly left open: the pilot
proceeds unmodified. Forcing named phrases into the pilot would hand-pick the sample
for exactly the phrases under adjudication; the three in-frame survivors are sealed in
the full sample and adjudicate there; the two ledger-absent survivors are answered by
their absence (they are not live candidates and need no adjudication). No annex is
created unless pilot calibration shows the message-generic boundary needs earlier
data.

Michael's pilot pass is task #216. Gate B remains unclaimed per docs/35 section 10.

## 2026-07-28: Session 59 (Fable). Replay-embed delivery validated and merged; the gate count corrected

The replay-embed delivery (opus/replay-embed, fifteen commits) validated clean and
merged: suite reproduced independently, registry harness 30 of 30, zero added em
dashes anywhere, site untouched, spend 0.00 USD with the refusal record carrying the
full budget preflight. The Alexandria Stage 2 embedding pass is COMPLETE: 26 of 26
shards, 837,025 vectors (684,853 press, 152,172 CREC), delta zero on both lanes, the
15-row congress-106 sliver named rather than left unexplained, 5.15 GPU hours,
resume mechanism exercised in production twice. The session's gate finding is
accepted and important: R-33.6 stands at 1 of 60 complete days and 2 of 200
party-days, not the 15 and 30 the X6 delivery counted, because X6 admitted
party-days written by earlier prompt lineages and pre-docs/28 stats schemas, which
docs/37 rule 13 forbids comparing across. The gate did not shrink; it was never as
full as counted. The v1.4 flip is therefore roughly two months of accumulation away
at daily cadence.

One integration fix at merge: the Y1 drift-documentation test asserted the committed
2026-07-25 artifacts remain defective, and failed the day production healed them
under the very inheritance fix it documented. Docs/37 rule 3 gains its mirror form:
a live artifact is never asserted to remain defective; defects are documented in
fixtures or literals, and the live tree is asserted in its healed state.

Remaining operator acts: the live replay dispatch (key lives only in Actions
secrets), the healthchecks signup activating H1, and the pilot annotation (#216).

## 2026-07-29: Session 60 (Opus). The model rater's answer sheet, generated locally at zero cost

The frozen-prompt second reading of the 200-item gold-set pilot is generated,
sealed, and committed on `opus/model-rater-run` (three commits, suite 883 to 892,
spend 0.00 USD). Under Fable's S59-lineage authorization the rater's transport was
this subscription session rather than the API, on the docs/03 precedent for
one-time subscription-scripted work. Everything else in the N4 contract held and
was verified: the frozen prompt only (`1aa84477`, matching the Y9 registration),
drift refusal on both session steps, per-item request hashes for all 200 items
re-derived from the live bundle at collect, and `rater-registration.json`
untouched. The reader is recorded truthfully as `claude-opus-5` beside the
registered `claude-sonnet-5` rather than in place of it.

The transport is a real second path, not a wrapper: `instrument_drift()` gates on
the five frozen prompt fields so the model field is the only one the session path
may differ on, `item_request_sha256()` addresses one item's request over the
instrument plus the exact block sent, session answers are validated against the
committed `annotation.schema.json` read from its owner, and both transports share
one parser so the sheet comes from one code path whatever read the items. The
collect step refuses an incomplete or invalid sheet and writes the manifest naming
every problem either way.

Sheet: 200 of 200, 0 errors, sha256 `363ecdfc`, 1317 s, 148 groups, 176 families.
Distribution is unknown-heavy (128 unknown, 41 nomenclature, 16 message, 11
procedural, 3 biographical, 1 private), driven by a literal reading of the message
test's completeness gate against n-gram windows that stop mid-construction. That
reading, the task F document-counting rule, and one shape boundary that was settled
mid-pass without revising earlier answers are all disclosed in
`delivery/RATER-packet.md` as triage material rather than presented as findings.
Also disclosed there: a stored memory line from an earlier session about
classifier-versus-LLM disagreement was in context before the first label, which is
an aggregate prior pointing the same way as the distribution.

The labels are triage input and never gold labels (docs/35 section 10.2). The sheet
is sealed for P4 and Michael should not open it before his own answer sheet locks;
#216 remains his and is untouched. No push, no intake, no metrics, no triage.

## 2026-07-29: Session 61 (Fable). Consolidation: governance mechanized, operating files compacted

Outcome: the first scheduled consolidation pass. The standing rules gained mechanical
enforcement inside Claude Code sessions, the rules still in force from Sessions 45-60
were promoted into their canonical homes, and CLAUDE.md was compacted to the R-V3
contract. Michael requested the pass and the harness work in session.

Harness enforcement: `.claude/settings.json` (committed) carries deny rules
(`git add -A`/`--all`/`.`, force push), ask rules for release acts (`git push`,
workflow dispatch, deploys) and guarded surfaces (pipeline/prompts, pipeline/config.py,
site/public, data/derived, docs/06), the PreToolUse hook
`.claude/hooks/governance_guard.py` enforcing the same rules against chained commands
plus bare `python` and the Article VIII freeze window, and
`disableBypassPermissionsMode`. Semantics verified against the Claude Code
documentation before design: deny rules do not survive bypass-permissions mode, ask
rules do, and deny beats ask beats allow across all settings files, so the local
allowlist cannot override these. The guard fails open on its own defect (docs/37
rule 4) and is tested against its live committed module (12 tests; docs/37 rules 1
and 2 applied to the harness itself). The hook was exercised end to end: deny on
`git add -A`, ask on `git push`, valid decision JSON on stdout.

Promotions: docs/37 rule 4 gains the import-time form (the S57 watchdog outage);
rule 14 gains worker-checkout isolation (the S50 uninvited rebase), probe independence
(the S46 startup_failure), and the governance guard itself. CLAUDE.md standing rules
gain the blinded-rating memory rule from Session 60: label-space memory is not
recalled during blinded work, and anything recalled before the first label is
disclosed in the packet as a prior.

Compaction ledger (R-V3.2): the CLAUDE.md "Current build state" bullets are replaced
by a build-history section. Each dropped fact and its home: Phase 1, 2, and 3 contents
and dates (docs/01, docs/02, docs/03 and its amendments; dates retained in the new
section), Phase 4 Sessions 1 and 2 evidence (docs/04 Sessions 1 and 2), the launch
snapshot (superseded by public S3; docs/26 History), docs/05/06/07 summaries (the
documents themselves; pointers retained). Operative decisions kept inline: completion
defined by §1.4; §13 locked; Actions plus API for recurring work; cheapest capable
option for one-time chapters; the 4080 for embeddings and tagging; local models never
write the chapter voice; api-keyed daily publication. The stale dated list in Current
status is replaced by the docs/27 calendar reference; completed items (Deep Archive
shards, silence wiring, Stage 2 embeddings, pilot instrumentation) are named as
complete.

Evidence: suite 892/0 before, 904/0 after (the 12 guard tests are the only additions);
zero added U+2014; site/public and data/derived untouched; no push, no dispatch, no
flip, no prompt or config change. Branch fable/s61-consolidation, rooted on
opus/model-rater-run because this record depends on the Session 60 entry; it merges
with or after the rater branch under the standing loop.

Next action: Michael restarts the session so the committed hook wiring takes effect,
runs one or two ordinary sessions to judge the ask-rule ergonomics, and reviews the
branch. NOW.md and the cross-session memory index were refreshed in the same pass.

## 2026-07-29: Session 61 (Fable). Two outages: domain suspension (operator act) and the collect gate crash (fixed forward)

Michael reported the site down. Two distinct failures found.

Domain: onscript.news resolves to Namecheap parking (198.54.117.242) because the
registrar swapped the nameservers to failed-whois-verification.namecheap.com pending
ICANN registrant-email verification. The Vercel deployment itself is healthy
(onscript.vercel.app serves 200). Registrar verification is Michael's act, filed as
task #220. The Bluesky handle TXT records ride the same zone and return with it.
Nothing paged for a domain-level outage because the external heartbeat (#203) is
still unregistered; this incident is that task's argument.

Collect: RUN A failed 2026-07-28 (run 30397343944) and 2026-07-29 (run 30448315180)
with a bare TypeError from privacy._scan_window reading _SALT directly. The S57
lazy-gate migration missed this third gate-touching call (S58 caught redact).
Collect's first privacy touch is deterministic.run -> phrases.build -> person_spans,
so the gate was never established on that path. Assemble and post stayed green on
prior data; the dead-man paged both mornings. Fix: _scan_window establishes the gate
through _require_gate. Two salt-less subprocess tests pin the shape (refusal with
the remedy message when no salt exists, first-use establishment when one does). The
new refusal test reproduces the TypeError with the fix reverted, so it is proven
load-bearing. docs/37 rule 4 gains the sweep rule with this incident named.

Evidence: baseline at origin/main 38fe64f is 883 tests, 880 passing plus 3 that
require the operator checkout's local state (raw shards, roster cache, X: embedding
store) and fail in any fresh worktree. With the fix: 885 tests, 882 plus the same 3.
The state-complete operator checkout runs the full suite green with the fix applied
(894 of 894; the count difference is the parallel branch's added model-rater tests).
Reproduction: C:\ProgramData\miniconda3\python.exe tests\run_tests.py.

Process notes: the operator checkout sat on the active worker branch
opus/model-rater-run when this session started, so the fix was built, validated, and
committed from an isolated worktree at origin/main and the worker checkout was
restored untouched. That worker's packet claimed the Session 60 number, so this
record is Session 61. Recovery: the 19:30Z collect pass runs on the fixed code and
picks up the two-day backlog; the site returns when Michael completes #220.

## 2026-07-30: Session 61, continued (Fable). The second collect defect: wall time past the workflow timeout

Michael asked why the site is three days stale. The privacy-gate fix held (no
TypeError since), but the 07-29 19:30Z collect was killed at exactly 2h00m by
timeout-minutes: 120, the same signature as the 07-28 morning cancellation.
Duration trend from the run ledger (gh run list, RUN A, minutes): 55 to 62
through 07-25, then 86 on 07-26, then 90 and 101 on 07-27, then the ceiling.
The growth tracks the W4 span-privacy scan and the X packages joining the
build, and the 3-day backlog pushed the total past 120. This is growth, not a
hang. The killed runs also left blank logs because python stdout was
block-buffered to the pipe and the kill dropped the buffer.

Bridge fix pushed under the fix-forward delegation: collect timeout-minutes 120
to 240, and PYTHONUNBUFFERED in the job env so the next run streams phase
timings and a future kill still leaves evidence. Suite in a stateless worktree:
882 passed plus the 3 known local-state failures, unchanged from the pre-change
baseline at the same commit. The durable fix is ordered separately: a
persistent person-span scan cache keyed by statement content hash and gate
generation, valid because the corpus is append-only and only new statements
need scanning.

Proof: the 07-30 09:30Z collect must complete green and the backlog days must
build. Last measured day is 2026-07-26; days 07-27 through 07-29 have no
collected data yet and render under the R-36.4 ladder until recovered.

## 2026-07-30: Session 61 (Fable), continued. Collect recovery proven; attorney packet validated; S62 hygiene merged

The 240-minute collect ceiling proved itself in production: RUN A green at 2h14m36s, a
duration the old 120-minute ceiling would have cancelled, with assemble and post green
behind it. First fully green chain since the outage began. The published day advanced and
moved the R-33.6 eligible set, which mattered below.

The attorney research packet (Opus, deliberately outside session numbering and outside the
repository) validated: repository footprint zero, verified byte-identical; the headline
federal-registration finding re-verified directly against TSDR; disclaimer and UNVERIFIED
discipline confirmed on all four documents. Contents stay out of the public record.

The S62 delivery (opus/s62-path-hygiene, three commits) validated and merged: suite 885 to
890 with zero failures reproduced independently, verifier mutations 15 of 15, registry
mutations 30 of 30, guard failure path exercised against a live injected violation, zero
added em dashes, footprint exactly the ruled paths. Deviations accepted as disclosed: the
replay manifests were not regenerated because their ladder numbers are R-33.6 gate evidence
and belong to the operational replay (#218); three allowlisted survivors carry reasons.
docs/37 gains rule 16: legal posture and operator machine identifiers never enter the
public tree.

One integration fix at merge: the r3 gate-progress test pinned whole-tree totals against
the live days tree and failed the moment production published a new eligible day. It now
restricts to one day's two lanes, exact under any tree. Third instance of the docs/37
rule 3 shape (X7 at S52, Y1 at S59, r3 here). The suite is a local instrument; scheduled
runs do not execute it, so the coupling surfaced only at this rebase.

Next: Monday 08-03 nomenclature flip decision under the health gate; green days
accumulating; silence boards expected to begin appearing as days advance.

## 2026-07-30: Session 62 (Opus). Collect performance: the W4 scan measured, cached, and reformulated

Outcome: the daily collect's growth from ~60m to ~100m+ and through the 120m workflow ceiling on
07-28/07-29 is now measured per stage in every run log, and the two components of the W4
person-span cost are fixed. The work order named the admitted-form scan as the dominant new cost.
Instrumenting it first showed that reading was half right, and the delivery covers both halves.

Branch opus/collect-perf, rooted on origin/main at b5b291a. Five commits, suite green at each:
885/0 at baseline, 911/0 after P4, 911/0 after the harness commit.

WHAT THE INSTRUMENTATION FOUND. Over 2026-06 (4,724 lane-1 units, one _doc_ngrams pass, the
operator workstation), _doc_ngrams cost 151.6s: person_spans 45.7s (the admitted-form sweep 25.5s,
the capitalized-sequence walk 20.2s) and the n-gram loop 101.3s, of which 36.6s was the
per-occurrence held-span interval test that W4 introduced and 64.8s the pre-W4 baseline. So W4
added 82.3s of the 151.6s and a clean-verdict cache can reach only 25.5s of it. The acceptance
target of "back near the pre-W4 cost" was not reachable by the cache alone, which is why P4 exists.

P1, phase timing. restore, mirror_pull, normalize and ledger_build each print one uniform
greppable line and record one number; the ledger build reports the span-scan share as its own
field, split into the admitted-form sweep and the capitalized walk because those have different
remedies. The restore runs in its own workflow step, so its cost crosses the process seam as
data/state/stage-timings.json, written by archive_restore with stdlib json rather than growing a
dependency on pipeline.config for one number; a test asserts that contract across the seam.
Timings are additive manifest fields only, and rebuild.py already excludes manifests from the
determinism hash.

P2, the clean-statement scan cache. One bit per statement text, only in the affirmative: no
admitted form occurs here. No offsets, no counts, no per-statement structure, no negative entries
(R-29.3 is absolute). The naive reading of clean, meaning no private OR quarantine span, has a
clean rate of 3 in 4,724 because unresolved capitalized sequences are in nearly every release; the
admitted-form verdict is the cacheable one, and over 2026-06 it was clean for 4,724 of 4,724.
Keys are HMAC under the privacy salt, not plain digests, because data/state is tarred into a
public release asset and an unkeyed digest would let anyone holding the public mirror test
membership and read the complement as "which statements contained a suppressed name". Invalidation
lives in the KEY, which commits to the cache version, the admitted-form fingerprint and the
entity-hierarchy version, so a stale in-memory set cannot serve a verdict from an older form list.
The header is validated too. Every failure mode resolves to rescanning.

Two defects were found inside P2 and are pinned by tests. The first cut wrote the carrier gzipped;
pipeline.redact handles gzip on its JSONL path but opens .json as text, so the Article XIII
redaction step would have raised "unparseable JSON, cannot prove it is clean" and failed CLOSED on
every collect, before the release upload and after the day's work, which is an authored outage
(docs/37 rule 4). The carrier is plain JSON like the redaction cache it extends. Second, the
cache-hit path never reaches _scan_window, where every other caller happens to arm the gate, so it
would have failed OPEN exactly when warm; the gate now establishes before any short-circuit and a
scrubbed-environment subprocess test proves activation and scanning both still refuse without a
salt. The cache constant is CACHE_VERSION, not METHOD_VERSION: the fingerprint registry test
correctly flagged the module, and the right answer was that a cache which never changes a verdict
must not announce an instrument change, so it is renamed rather than exempted.

P3, verdict preservation at production shape. The ledger is asserted byte-identical cold cache,
warm cache and no cache over a deliberately contaminated fixture corpus, over real committed prose
from the published day files, and over the append-only shape the daily run actually has.

P4, the held-span reformulation (added scope, stated). intervals_overlap is true exactly when two
half-open ranges share an integer position, so "does this occurrence touch a held span" is "are
there more held positions before its end than before its start". One prefix walk per document
answers every occurrence. Real releases carry a mean of 28 held spans (max 345 over 2026-06) and
the engine walks each document twice. The loop went from 101.3s to 56.1s on the same slice, below
the 64.8s it cost before the check existed, because a held occurrence is now skipped before the
string join and the two boilerplate probes. A randomized probe found the one case where the two
formulations differ, a degenerate zero-length range, so the engine's guarantee that it never
produces one is now a test rather than an assumption.

TIMED EVIDENCE. Estimator: wall-clock seconds from time.perf_counter around each stage, single
threaded CPython 3.12.10 on the operator workstation (Ryzen 7 5800X, 8 cores) under light
concurrent load. Unit: seconds. Window: the 19 mirror month files 2025-01 to 2026-07, which is
what fetch.pull_range(config.STAGE1_EPOCH, today) produces on the runner; the local 25-year mirror
is not what the daily run walks. Denominator: 76,023 records, 75,989 statements, 75,824 lane-1
units, 243,493,544 lane-1 characters, 339,836 ledger phrases (identical in every run below).

Rerunnable, from a checkout at the stated commit:

    C:\ProgramData\miniconda3\python.exe scripts\measure_ledger_build.py --no-cache   # before
    C:\ProgramData\miniconda3\python.exe scripts\measure_ledger_build.py --paired     # after

Before, at 40717cc (P1 instrumentation only, W4 as shipped): mirror_read 2.3s, normalize 1,906.7s,
ledger_build 3,999.2s, of which person_spans 968.3s (24.2%) split into the admitted-form sweep
709.5s and the capitalized walk 258.8s. Total 5,908.2s, 98.5 minutes, which matches the observed
production run and confirms nothing large sits outside these stages. The admitted-form sweep is
73 percent of person_spans at corpus scale against 56 percent on a single month, because
_SCAN_MEMO is capped at 400k windows and cleared wholesale on overflow, so the full corpus repays
hashes a month slice never loses.

After, at c9b2495, both builds in one process over one normalize pass and one identical statement
list: normalize 1,402.1s, ledger_build_cold 2,447.7s (span_scan 919.5s, admitted-form 675.6s),
ledger_build_warm 1,766.8s (span_scan 257.3s, admitted-form 4.3s). Warm cache hit rate 151,626 of
151,648 calls; the 22 misses are the 11 statements that really do carry an admitted form and are
rescanned in full every run, which is the design. Per-unit ledger cost 52.7 ms before, 23.3 ms
warm after.

CONTROLLING FOR THE MACHINE. normalize is untouched by this work and took 1,906.7s in the before
run against 1,402.1s in the after run, so cross-run load is real and had to be handled rather than
ignored. The right control is span_scan_s, which is the same code doing the same work inside the
measured stage: 968.3s before against 919.5s in the cold after pass, a ratio of 0.950, so
conditions during the ledger build differed by about 5 percent and the before run's normalize
simply overlapped this session's heaviest suite runs. Adjusting the before build by that control
gives 3,797.7s.

  ledger_build, before, control-adjusted        3,797.7s
  ledger_build, after, cold cache               2,447.7s   (-35.5%, the P4 reformulation)
  ledger_build, after, warm cache               1,766.8s   (-27.8% again, the P2 cache)
  net                                                       -53.5%

The cold-to-warm number carries no cross-run noise at all: same process, same statements, back to
back. The admitted-form sweep goes from 675.6s to 4.3s, which is the 99.4 percent the append-only
corpus was always owed.

VERDICT PRESERVATION AT PRODUCTION SCALE. All three builds produced 339,836 ledger phrases over
75,824 lane-1 units, across two different checkouts and three cache states. That corroborates the
byte-identity tests on a corpus no fixture reaches.

BACK NEAR THE PRE-W4 COST. The residual W4 cost in the warm build is span_scan_s 257.3s, or 14.6
percent of the build, and it is the capitalized-sequence walk, which is not cacheable: 99.94
percent of releases contain an unresolved capitalized sequence, so its clean rate is 3 in 4,724.
The warm build is therefore at most 14.6 percent above a build with no W4 person-span work at all,
and in practice below that, because the prefix loop measured faster than the pre-W4 unchecked loop.

EXPECTED STEADY-STATE COLLECT WALL TIME. The three measured stages fall from 5,908.2s (98.5
minutes) to 3,171.1s (52.9 minutes). The workflow adds restore, extraction, the derived builders,
redaction, the tar and upload, the attestation and the data commit; the 07-28 and 07-29 runs hit
the 120-minute ceiling against a measured core of 98.5 minutes, so that remainder is at least
about 20 minutes, and part of it also improves because build_derived, build_concordance and
build_awards call _doc_ngrams too. Expect roughly 75 minutes in steady state, and one run about 11
minutes longer immediately after deployment while the cache is cold. The cache rides
data/state/clean-scan-cache.json into state.tar.gz and back through the W3 restore allowlist,
which merges every data/state path, so the warm state survives between runs; a lost or invalidated
cache costs one cold run and nothing else.

NEXT LARGEST STAGE, NOT THIS WORK. normalize is now the second largest stage at 23 to 32 minutes
for 76,023 records and does not touch privacy at all. It is untouched here and is the obvious
candidate for the next performance round.

Reserved for Michael: nothing was pushed, dispatched, deployed, posted or flipped. The timeout
bridge at 012fa7b is untouched and its revert rides a later ruling once production confirms the
new steady state.

## 2026-07-31: Session 63 (Fable). Watchdog edge probes: domain health and registrar state

The 2026-07-29 registrar suspension was invisible to both existing watchdog signal
classes: Namecheap swapped onscript.news's nameservers to
failed-whois-verification.namecheap.com over registrant-email verification, every
run stayed green, every manifest advanced, and the site simply stopped being what
the domain served. Nothing paged; #220 was filed by hand. The domain sits
downstream of everything the run-level and data-level classes observe, so this
session adds an edge-level class with two probes, both in pipeline/watchdog.py and
both scheduled by the existing watchdog workflow.

Domain health fetches https://onscript.news/ and requires HTTP 200 plus the built
site's og:site_name marker, so a parking page's own 200 alarms naming the served
state; a name that stops resolving, or a host unreachable the same way on all
three attempts, alarms naming the resolved state (a registry hold pulls the
delegation, so serverHold looks like a dead name from outside). Registrar state
queries https://rdap.org/domain/onscript.news (the IANA bootstrap redirector; 302
to Identity Digital for .news) and alarms on hold, redemption period, or pending
delete status tokens in either RDAP spelling, and on expiry under 30 days. On both
probes a bad state must survive every attempt before it pages, and transient
network trouble skips and logs: rdap.org throttles by IP and answered its first
query in over 20 seconds, so a flaky third-party probe is a note, never a page.
Alarms page through the existing ntfy path and the probe exits 0 (docs/37 rule 14,
one alert per failure mode).

The marker constant is pinned against its owner, the single head template in
pipeline/site.py, and against the committed site/public/index.html (docs/37 rules
1 and 2). The RDAP fixture is the registry's real record captured 2026-07-31:
expiry 2027-07-14, status client transfer prohibited, last changed 2026-07-29,
which is the suspension's resolution timestamp. Local watchdog runs stay offline;
the workflow passes --probe-domain and --probe-rdap, and the probes activate when
the commit lands on the default branch, stated in comments in both files.

Evidence: fresh-worktree suite at origin/main a2ae3d7 is 890 tests, 887 passing
plus the 3 known local-state failures (roster cache, raw shard, X: embedding
store); with this delivery it is 907 tests, 904 passing plus the same 3, so the 17
added tests are green and no existing test moved. Reproduction: C:\ProgramData\miniconda3\python.exe tests\run_tests.py. Built
and committed in an isolated worktree at origin/main; pushed in the clean cron
window at about 04:45 UTC with nothing queued or in flight and the next slot at
09:30 UTC.

## 2026-07-30: Session 64 (Opus). The pilot annotation is a calibration record, not a gold set

Outcome: the 200-item pilot could not be adjudicated. Pass 1 was performed under an
inverted standard, the guide taught that standard, and the session delivered the
corrected instrument and a re-issued packet instead of metrics. Branch
`opus/goldset-pilot-processing`, six commits over the three cherry-picked from the
model-rater branch, suite 890 to 927 with zero failures.

Evidence for the ruling, denominator the 200 sealed items or the 155 pass-1 message
labels: `unknown` was chosen 0 times, message 155 times, and of those 155, 141 left
the task B completeness answer blank and 3 answered it no. The guide makes
completeness a necessary condition for message and calls unknown the safe default,
so a pass that never reached for unknown and skipped the gate on 144 of 155 message
labels read the sentences rather than the phrases. Class agreement with the frozen
prompt model reader is 45 of 200, observed 0.2250, and one cell carries it: pass-1
message against model unknown, 121 items, against 34 in every other off-diagonal
cell combined.

The guide taught the error. Its first task A worked example labelled `after the
supreme court` a message because the member was responding to a Supreme Court
ruling, which is the surrounding sentence supplying the meaning. Section 3.1 is new
and names the trap with the cover-the-sentence test and a worked pair from one
sentence. The offending example was removed rather than re-labelled, because the
phrase is a sealed full-sample item and re-labelling it would decide that item from
inside the guide. Two pilot items whose class the guide states outright
(`letter is available`, `was elected to serve`) are disclosed rather than changed,
for the same reason, and are a sampling question.

The app now refuses a message label task B does not support, in both orderings, and
carries a standing reminder that the phrase is the unit and unknown is the safe
default. Amending the guide invalidated the model rater's freeze by design; the
registration was re-frozen deliberately and now records what it supersedes, so the
committed model sheet stays attributable to the instrument that produced it.

Seal finding, fourth instance of the docs/37 rule 3 shape after X7 (S52), Y1 (S59),
and the r3 gate test (S61), and the worst placed: `goldset_seal.py verify` rebuilds
the public-impact oversampling set from the live `data/derived/days` tree, so every
published day moves the rebuilt draw for a sample that never moved. It reported a
false mismatch. Pinning the tree to the sealing commit `36527f6` reproduces
`7facc4d2` exactly with the universe fingerprint matching and all 200 pilot ids
identical. Under docs/35 section 3 a mismatch orders a re-seal, and a re-seal after
labels exist is what the sealing rule prohibits. `verify` gains `--as-of REF`;
whether it should pin its own impact input is a sealed-kit contract change and is
Fable's.

Also recorded: the 2026-07-28 files under `intake/pilot/single/` and `metrics/pilot/`
are synthetic rehearsal outputs from the annotation-ops build. They predate both real
answer sheets and could not have read either. None of them is committed and no number
in them measures anything.

Pass 2 is re-issued as `michael-pass2` over the same sealed 200 items, order
re-randomized (0 of 200 shared positions) and on its own storage key so no pass-1
answer preloads. Publication of the packet is disclosed as a corrected pass, not an
independent one: between passes the rater learned the model reader's aggregate
distribution and the 121-item message-versus-unknown cell, which is one-directional
information. Gate B remains unclaimed and independent replication still means labels
from someone who is not the author.

Next: pass 2 is Michael's act (#216). Intake, triage, and every metric run on pass 2
only. R-29.2 and R-33.1 stay closed.

## 2026-08-09: Session 65 (Fable). The adversarial review, and the four parked branches consolidated

Five-lane adversarial review of the whole system (market and distribution; CI and security;
pipeline code and suite; data integrity with live citation fetches; docs, governance, and
schedule), requested by Michael in session. The full record is
X:\onscript-data
eviews6-08-09-adversarial-review.md and imports as docs/39 under the S66
order (task #259). Headline findings: the 3-distinct-unit citation claim is breached on three
live phrase pages by a near-duplicate joint release the byte-identical unit key cannot collapse
(about 16 percent of evidence entries carry an uncollapsed pair); a latent stored XSS sits in the
dark concordance render; first-carrier attribution renders unavailable on 88 percent of phrase
pages; the rollout calendar had zero flips since launch while roughly nineteen commits of
finished work sat unmerged on four local branches; distribution is effectively zero and
unmeasured. Independent re-verification passed 6 of 6 citation containment checks, found zero
bioguide leaks across 673 rendered files, and confirmed the niche unoccupied. Tasks filed: #259
(integrity session, S66) and #260 (repo hardening, analytics, contact clicks). Order 2, the
polish wave, is written and gated behind S66 plus this merge.

This session then executed the consolidation the review ordered. Isolated worktree at
origin/main 7784628; merge order opus/collect-perf, opus/s65-voice-status,
fable/s61-consolidation, opus/goldset-pilot-processing; suite green at every step: 907, 933,
961, 982, 1028, zero failures throughout. Conflicts were resolved by keeping both sides verbatim
(pipeline/util.py took the rule-16 path helper and the stage-timing block together; docs/37 keeps
both amendment lines; docs/26 splices are chronological at the 07-29 to 08-01 seam, entry order
following merge order where same-day sessions interleave). One integration fix:
tests/test_governance_guard.py carried a literal operator path that predates docs/37 rule 16 and
the path-hygiene suite guard caught it at merge; the assertion keeps its point with a neutral
absolute prefix. The only pipeline/config.py change in the whole integration is the goldset
branch's annotation_packet flag, present and False; no prompt, threshold, workflow, or FEATURES
flip anywhere.

Session numbering is reconciled by annotation, not rewriting, because committed records are
pinned history: S60 is the model rater; the number 61 was claimed twice on 2026-07-29 and both
records stand, the outage line as the mainline S61 and the consolidation line as the Fable lane;
the number 62 was likewise claimed twice, the collect-performance session holding the header
while the path-hygiene delivery is recorded inside the second S61-continued entry; S63 is the
watchdog edge probes; S64 the pilot-annotation calibration; S65 this session; S66 is assigned to
the ordered integrity session. From here the tail is single-headed and numbers are claimed from
this file at origin/main only.

With this merge the governance harness (.claude deny and ask rules, the PreToolUse guard, bypass
disabled) reaches the default branch for the first time; sessions must restart to load it, and
its known alternate-spelling gaps are docs/39 findings assigned to S66. The durable collect fix
and the recalibrated status alarms also land here; the red status readings that paused the flip
gate should clear on the next scheduled pair, which Monday's flip decision can read. Pushed at about
19:10 UTC on 2026-08-09 with nothing queued or running and the 19:30 slot, which drifts late,
not yet started, so tonight's pair is the first production exercise of the merged stack. The
operator checkout and its in-flight annotation files were never touched.
## 2026-08-09: Session 66 (Opus). The integrity order: a cosigned release counts once

ORDER S66, packages 1 through 8, executed in an isolated worktree on `opus/s66-integrity` off
`origin/main` at a10c695. Suite 1028 to 1081, zero failures throughout, one commit per package.
No API calls, $0. Nothing pushed, nothing dispatched, no flag flipped.

S66-1 is the P0 and the order's stated root cause did not survive measurement. The review read
`joint_group` as exact-text only; `apply_families` has assigned near-duplicate family ids since
W7, so folding the document-family identity into the unit key changes nothing for the pair that
caused the finding. The Cortez Masto and Rosen Nevada airports releases score Jaccard 0.647
against a 0.72 bar and never form a family at all. The real gap is that the standing rule names
joint AND COSIGNED releases and only the joint half was ever built. A cosigned release is one
announcement two offices publish under their own letterheads, each with its own dateline, name
order, and member quote, which is exactly how the texts diverge below a similarity bar while the
announcement stays single. `document_families` now recognizes it: a pair the existing MinHash
retrieval already paired, same day, two offices, whose headlines each name the other member, is
one project unit. The decision is a boolean on reciprocal headline naming, so no threshold moved
and the quorum stays at 3. Measured over 2026-07-06 to 2026-07-10, 53 candidate pairs yield 15
cosigned pairs and every one is genuine; requiring retrieval is what removes the surname
collisions (two Smiths, two Scotts) that naming alone produces. Validated against the real
2026-07-09 corpus into a temp directory: 007eacff261c652d, 2dc5adb851e6e29d and e0b16e162cdabc40
fall from 3 grounded units to 2 and lose their evidentiary section, while control phrase
2804ea76c2dafbc4 keeps 3 units and its section. METHOD_VERSION moves to document-families-v3 at
the owning stage and the evidence slice inherits it into its cache key, so no count measured
under the superseded collapse is served. One correction entry names all three pages, appended as
a pure addition (21 added, 0 removed) with the checkpoint at 7.

S66-3's diagnosis also moved, and the repository's own history settles it. RUN B is exonerated:
commit 8b8a02e (assemble) renders 0 of 627 phrase pages as "member name unavailable" and commit
7784628 (post) renders 553. RUN C re-renders the whole site on a bare checkout with no state
restore and commits it over RUN B's correct output about an hour later. The transport chain was
intact the entire time. `post.yml` gains the restore, placed after posting and fail-soft
throughout so it can never cost the irreversible act, and `site.py` now says ROSTER EMPTY out
loud instead of returning `{}`. The regression test is the general rule: any workflow that runs
`pipeline/site.py` must also run `pipeline.archive_restore`.

The rest. S66-2 escapes the concordance citation URL and adds poisoned-URL tests for every dark
render plus a source-level rule so a new render cannot reintroduce the hole. S66-4 replaces the
homepage note that claimed the model voice was unbuilt while the same page showed the other
party's line generated and verified, and states plainly that Lane 2 is empty; both strings live
in `public_strings` with live-read probes. S66-5 stamps withdrawal, an interpretation floor, and
the epoch into `discipline.json`, additively, with the floor stamped and never applied. S66-6
closes three quiet failure modes: `post.yml` asserts its trigger by path before touching a
credential, `assemble.yml` passes the dispatch day through env, and `pipeline/freeze_window.py`
plus `freeze-check.yml` make Article VIII machine-enforced on every push. Writing that test found
a real bug: `lstrip("./")` eats the leading dot of `.github`, which would have exempted every
workflow from the freeze it exists to enforce. S66-7 scrubs the operator path from docs/16 and
leaves the DEEP packet's two paths, which are the evidence for their own claim. S66-8 imports the
review as docs/39, byte-identical.

Two things stay open for Michael. `data/derived` and `site/public` are deliberately not
regenerated; production rebuilds them on the first run after the push, and only then do the three
phrase pages actually lose their quorum claim in public. `tests/_tmp_watchdog` exists only in the
operator checkout, which no other session may touch. One question is referred to Fable at
validation: whether `discipline.json` should stop being emitted rather than carry a withdrawal
stamp. The stamp is what shipped, because the order said not to act on that judgment alone.
## 2026-08-09: Session 67 (Opus). The polish order: a front door, and the curves out front

ORDER S67, packages 1 through 9, executed in an isolated worktree on `opus/s67-polish` off
`origin/main` at cc3b784. Suite 1081 to 1165, zero failures throughout. No API calls, $0. Nothing
pushed, nothing dispatched, no flag flipped, and `data/derived` and `site/public` are deliberately
not regenerated; every render and card build in this session went to a temp directory.

The order's design register held: system fonts, the palette and the density on auditor surfaces
are unchanged. What moved is reading order and findability. The homepage now opens with one
sentence in plain words and a line to Methodology and About, above the heading, the status header
and every banner, because a stranger arriving from a shared link previously met a temporal-state
ladder first. The participation table and the classification lanes moved into collapsed
disclosures with plain summaries; nothing was thinned, and a test asserts every number those
blocks carried before is still in them.

S67-2 is the flagship. The adoption curve draws distinct offices per party per day with a dash
pattern as well as a hue, because about one man in twelve cannot separate these two hues and a
grayscale screenshot loses them for everyone; the legend names both cues in words. Every stroke
resolves through a stylesheet token, so the chart moves with the dark theme instead of leaving a
black line on a black panel. The homepage gains one exemplar chart per party, side by side, picked
by code and by a rule printed under the charts: that party's highest single-day office count in
the trailing 90 days among phrases that reached the coordination floor, ties to the earlier first
appearance then the slug. Per party and never pooled, because the pooled top-20 measured 88
percent Democratic (#146) and pooling would publish the larger caucus twice on most days. The
window anchors on the day being shown rather than a clock, so a re-render is byte-identical. On
the live corpus tonight both parties qualify: "the supreme court" at 45 offices on 2026-06-30 and
"defense industrial base" at 33 on 2026-07-22.

S67-3 takes the project's first third-party runtime package, and takes it for decoration, so the
fence is the design. Pillow is pinned with artifact hashes, recorded in the SBOM as an optional
dependency, imported inside `pipeline/cards.py` and nowhere else, and called only from a wrapped
skip-and-log builder in `run_assemble` that runs after the day summary and the manifest and before
the site render. Day-one state is no Pillow and no cards directory, which is exactly what every
live deployment looks like now and renders the site that shipped yesterday. The CI install cannot
fail the run. Determinism is proven rather than asserted: no clock reaches a pixel, and the font
is Pillow's embedded 6x11 raster upscaled with integer NEAREST, because `load_default()` returns a
FreeType face on any Pillow built with FreeType and its hinting is not guaranteed identical
between the Windows wheel and the manylinux one. 640 cards over the live corpus, 4.6 MB, 8
seconds, and an unchanged card is not rewritten so the data commit does not churn. The look is
blunt and instrument-like; a designed typeface later means a vendored TTF, never a system lookup.

S67-6's surface form needed a ruling the order did not anticipate. `phrase-evidence.json` is
contractually metadata-only, locked by its own test, and a raw surface form is by definition a
fragment of a source statement. Rather than quietly widen that contract, the surface publishes
through its own artifact, `phrase-surfaces.json`, with its own gate and its own revision, and the
evidence slice is untouched. The revision is deliberately not named `*METHOD_VERSION`: it selects
which already-measured spelling to display and no count, denominator, quorum or ranking reads it,
so folding it into the measurement fingerprint would make a cosmetic edit announce itself as an
instrument change. It does participate in the evidence cache key, so entries production cached
before surfaces existed are recomputed rather than served back empty.

The rest. S67-4 links the exports page from the nav as Data, retitles it Data and API, puts the
three Atom feeds in every footer where a reader can see them, adds `config.CONTACT_EMAIL` as a
plain constant whose emptiness is the whole off switch, and adds one deferred same-origin visit
counter. Because the site now loads a script, the footer promise of "No tracking and no external
requests" and the module docstring claiming no analytics were corrected rather than left standing.
S67-5 adds a dark variant of the one CSS block, lightening the party hues rather than reusing
them, with contrast asserted for both palettes including that the two party hues do not differ by
more than 2.0 in contrast on either theme. S67-7a builds the essays surface on the posts.html
rule, one notch stricter: content is the gate, there is no flag, and zero essays means zero bytes
and no nav link. No prose was drafted. S67-8 folds in the replay dispatch the Fable session
prepared, byte for byte, after verifying it parses, that its pins match collect.yml's, and that
the flags it passes are flags the script defines. S67-9 gives the disabled cosigned collapse a
loud line naming its consequence; writing that test found `sys` was never imported in
`document_families`, caught by the real-mirror G1 test rather than by a fixture.

Two existing tests moved, both mechanically. `test_accessibility`'s palette scrape read the whole
stylesheet and now reads the first `:root` block, because the stylesheet declares the palette
twice; its assertions are unchanged and the dark palette has its own contrast test. `test_g1`
asserted `requirements.lock` was empty and now asserts what it was always for, that the Alexandria
GPU stack never becomes a pipeline dependency, plus that the pinned set is exactly the one
sanctioned package with artifact hashes. `test_x11`'s SBOM package set gains Pillow, which the
order authorised.

The P1 assets were written to `X:\onscript-data\drafts\P1-assets\` and nothing from there enters
the repository. The chart is the paired weekly-overlap line Michael's edit note asked for, with
the 75 D-greater weeks shaded and a dash pattern as the non-color cue, and the script refuses to
write it unless its recomputed aggregates equal the published S1.9 card. They do, exactly: 105
matched weeks, 75 with Democrats higher, means 0.00176 and 0.00095.

The receipts pull surfaced a real problem worth naming. Ranked without a nomenclature filter, the
five highest-peak Democratic 5-grams of Congress 117 are all bill titles, and `is_nomenclature()`
cannot catch them: only `verdicts-119.json` exists, so the verdict lookup returns None for every
phrase in that window and silently filters nothing. `bill-titles-117.json` is present, so the
receipts are ranked with the docs/19 name-span strip instead, which removes the outright titles.
Procedural and ceremonial language still survives it, which is the docs/38 H3 result appearing in
a second window rather than a new defect. What shipped is five phrases with six member, date and
URL receipts each, and a header telling Michael to cut any that still reads as a name rather than
a message. That is the same signal the gold-set pilot exists to resolve, and no threshold was
touched here.

## 2026-08-10: Session 68 (Opus). The two runs were never serialized, and the day file proved it

ORDER S68, an urgent forward fix under docs/27, executed in an isolated worktree on
`opus/s68-race-fix` off `origin/main` at cbb280b. Suite 1166 to 1192, zero failures. No API calls,
$0. Nothing pushed, nothing dispatched, no flag flipped, and no commit anywhere under
`data/derived`: day 2026-08-09 heals in production tonight.

THE INCIDENT. RUN A was created at 10:41:20Z, ran 1h38m, and pushed its data commit cbb280b at
12:18:15Z. RUN B (31386662898) was created at 12:09:00Z, while RUN A was still in_progress, under
a concurrency group both workflows share with `cancel-in-progress: false`. At 12:19:58Z RUN B's
push step fetched 752fe29..cbb280b, rebased its own data commit onto it, and died on CONFLICT
(add/add) in `data/derived/days/2026-08-09.json`. RUN C skipped, correctly. Nothing was lost but
RUN B's build.

THE MECHANISM. Three lines carry it. `deterministic.py:52` sets RUN A's focus day to
`days_present[-1]`, the newest `published_at` in the corpus, not the clock. `build.py:718-738`
writes `days/{focus_day}.json` unless that day is already final. `run_assemble.py:358-359` merges
the Daily Lines through `util.read_json(day_file, {"day": day})`, which creates the file when it is
absent. So the only window in which two runs write the same day file is its first write, and RUN A
normally reaches it alone and hours early: on 08-04, 08-06, 08-07 and 08-08 the day's own morning
collect created that day's file, because a few of that day's releases were already mirrored.

2026-08-09 was a Sunday, and no statement dated 08-09 was in the mirror at any point that day. The
committed manifests say so in their own hand: `collect-2026-08-09.json` at c631f25 (the 09:30
pass) and again at adb6149 (the 19:30 pass) both report `focus_day 2026-08-08` over a corpus
ending 2026-08-08. Sunday's six releases arrived in Monday's mirror publication, so
`collect-2026-08-10.json` at cbb280b is the first run in the series to report `focus_day
2026-08-09`. Its ADD of the day file met RUN B's ADD of the same path from a checkout that
predated it. An add/add rebase conflict is not a race that sometimes resolves; it is the only
outcome.

THE ATTRIBUTION THE ORDER GOT WRONG. The S65 merge is not the cause, and the log holds its own
control. `a10c695` landed at 19:09:51Z on 08-09, between the two Sunday collects: the earlier
manifest carries no maturity fields and the later one does, so those two runs sit on opposite
sides of the merge and report the same focus day for the same reason. The three S65 commits touch
`ops.py`, `run_collect.py`, `distill.py`, `site.py`, `status_exports.py`, and a four-line comment
in `run_assemble.py`. None touches focus-day selection, the day-file write, `readiness.py`, or the
gate that picks RUN B's target, and the focus-day line has not changed since `11d27da` on
2026-07-10. S65's gate did not even engage on the incident run: this morning's manifest reads
`collection_mature: true, comparison: judged`. What did change on 08-09 was upstream's calendar.

The 08-08 overlap cost nothing for a reason worth writing down, because it is why the group's
failure to serialize went unseen: RUN A's 355f685 added `days/2026-08-08.json` while RUN B's
06056a1 modified `days/2026-08-07.json`. Different files. Luck, not scheduling.

THE FIX. `assemble.yml` gains a fail-closed serializer, `scripts/wait_for_collect.py`, that runs
before the tree is read: it polls the Actions API every 60 seconds while any `collect.yml` run is
queued or in progress, logs a line per cycle, and past a 150-minute bound or three consecutive
unreadable polls exits 1 into the dead-man. It matches the workflow by FILE, never by display
name, which is the docs/39 lesson `post.yml` already learned. `proceed` is reachable only from a
successful poll that saw nothing running, so an unknown state never walks into a known race. Day
one is the ordinary day: no live collect, first poll, exit 0 in about a second. The shared
concurrency group is kept and is not trusted, and the workflow now carries both run ids and both
overlap windows in a comment so the next reader does not delete one of the two as redundant.

Two things the order did not anticipate, both mechanically necessary or the fix would have been
theatre. First, waiting alone would not have saved the run: a scheduled workflow checks out
`github.sha`, the default-branch tip from when the run was CREATED, so RUN B would still have held
752fe29 after the wait and still committed an ADD of the file RUN A added at 12:18:15Z. The tree
is now resolved with `ref: main` in a second, authoritative checkout after the wait, and the first
checkout is marked provisional; it exists to fetch the serializer. Second, `contents` does not
cover the Actions API and an explicit permissions block sets every scope it omits to none, so the
job gains `actions: read`; without it the gate would read 403 as an unknown state and refuse every
day. The job timeout moves from 60 to 210 for the same reason: a JOB timeout cancels rather than
fails, and a cancelled job skips the `if: failure()` dead-man, so a 150-minute bound under a
60-minute budget would have converted a loud failure into a silent one. The wait step carries its
own 155-minute timeout, which fails the step and does reach the dead-man.

WHAT HEALS ITSELF. Day 2026-08-09 has RUN A's stub on main, `daily_lines: null`, and no
`assemble-2026-08-09.json` manifest, so it is not final and tonight's 21:30Z pass will select it
through the readiness gate exactly as the gate is designed to. That write is a modify over an
existing file, so it cannot reproduce the add/add even without the serializer. Sunday 2026-08-02
assembled and published normally, so the thin Sunday is not itself an obstacle.

WHAT DID NOT HEAL, AND HAD NEVER WORKED. This record first stated that the Monday digest was sent,
reasoning that `_owners_brief()` runs inside `run_assemble.py`, which completed, while the failure
came two steps later in the push. The run log refutes it. At 12:19:29.08Z run 31386662898 printed
`[ntfy-failed] OnScript brief <U+2014> RED: coverage, verifier_drop: 'latin-1' codec can't encode
character U+2014 in position 15: ordinal not in range(256)`. `_owners_brief()` completed and
`ops.ntfy` failed to SEND. An ntfy title travels in an HTTP header, `http.client` encodes header
values as latin-1, and `brief.py` titled the digest with U+2014 at exactly position 15, right after
"OnScript brief ". The failure is deterministic and the literal was constant, so the finding is
larger than one lost Monday: the Owner's Brief has almost certainly never been delivered on any
Monday since `FEATURES["owners_brief"]` flipped. The `except` in `ops.ntfy` caught it every week
and printed one line into a log nobody reads, which is what a skip-and-log costs when it wraps the
send itself rather than an optional extra.

S68-5 fixes it at the owner. `ops.header_safe` renders any header value ASCII by construction, so
no caller can cost a page a character it happened to contain; the body still goes out as UTF-8 and
keeps everything it had. The narrowing is to ASCII rather than latin-1 on purpose, because ntfy
decodes header bytes as UTF-8 and a merely latin-1 title would satisfy `http.client` and arrive as
mojibake, a quieter failure than the one being fixed. Characters this project actually writes get a
readable transliteration; anything else costs a glyph, never the notification. The brief's own
literal becomes "OnScript brief: {headline}", which docs/25 wanted regardless. An audit of all nine
`ops.ntfy` call sites found the brief was the only one with a non-ASCII TITLE; four carry U+2014 in
the BODY (`announce.py` twice, `post_bluesky.py`, `run_collect.py`) and were never at risk, because
the body is sent as encoded bytes. Tonight's evening pass is therefore the first Monday digest that
can actually reach Michael's phone, and only if this branch is pushed before it runs.

TESTS. `tests/test_s68_run_serialization.py`, seventeen cases, driving the live script's own loop
with the clock and the API injected rather than a second copy of the decision (docs/37 rule 1):
wait, proceed, bound exceeded, the retry-then-fail error budget, the property that no failed poll
can ever produce `proceed`, and three that assert the workflow against the module's own constants,
including that the job budget still covers the bound. `tests/test_s68_ntfy_encoding.py`, nine more:
the exact title that died replayed through the fixed owner, arbitrary non-latin-1 codepoints, the
body proven to keep what the header gave up, the totality of the guarantee over hostile input, the
brief's literal, the real `build_brief` over the committed corpus driven through `send_brief` and
`ops.ntfy` with only the network replaced, and an `ast` walk of every `ops.ntfy` call in every
pipeline module holding the whole title surface ASCII.

PARKED FOR A RULING, NOT IMPLEMENTED. Two observations the order's scope did not cover. RUN A's
stub for a day RUN B is about to assemble carries only `top_synchronized`, which
`run_assemble.py:372` recomputes anyway, and the withdrawn discipline block; having a single
writer create the day record would close the collision at the source rather than at the scheduler,
but it changes what RUN A writes and needs Fable. Separately, this morning's page fired on a
Sunday because S65's maturity arm reads the same-weekday baseline while the anomaly arm compares
against an all-days trailing median: 6 statements cleared the Sunday readiness bar, so the day was
judged mature, and then it was measured against 141.5. That is the shape of false page S65 exists
to prevent, arriving through the seam between the two baselines rather than through the gate.

## 2026-08-10: Session 69 (Fable). The docs/29 operator inputs resolved; task #204 closed

Michael supplied the four rulings docs/29 section 6 still owed, in session, and this entry
records them with their follow-through.

1. Corrections channel (item 40): hello@onscript.news is RATIFIED as the public corrections
   and contact channel, the same address the About page began rendering with the S67 deploy.
   Recorded honestly: the Namecheap forward behind the address did not exist at ratification
   time, so mail to it bounces until Michael creates the forward; that click is his and was
   handed to him with exact steps in session. No dedicated corrections mailbox is created; the
   one address serves both purposes until volume argues otherwise.
2. Structured review sample (item 54): ACCEPTED. docs/07 section 3's weekly ritual now runs
   scripts/reproduce_subset.py and spot-reads the deterministic sample in place of ad-hoc
   skimming; the ritual budget moves from 15 to 15-20 minutes. Amended in this commit.
3. Service metrics over followers (item 57): ACCEPTED, with a correction to the adjudication's
   own pointer: no follower clause exists anywhere in docs/23, so the amendment lands where the
   clause actually lives, docs/07. The S3 ladder's advance criterion drops the 1k-followers arm
   for "30 unbroken days green on the published status SLOs and a first external citation or
   embed", and health number five retires follower counts with the reason stated: accounts that
   solicit no engagement have followers that measure posture, not reach. Amended in this commit.
4. SLO ratification (item 52): Michael delegated the review and decision. Reviewed against the
   live status surface and RATIFIED AS PUBLISHED: source freshness 36 hours, verifier drop 0.25
   over the seven-day window with the S65 sufficiency floor and the spike-over-thirty-day
   comparison, posting parties 2, and the three-window publication design that keeps a recent
   breach from hiding behind a healthy long window. One watch item recorded rather than acted
   on: August recess thins the verifier denominator, so the drop rate runs hot in exactly the
   weeks least able to bear a threshold judgment; if it still reads red once volume returns in
   September, the monthly review owns the question. No number changed today.

Same-day operator completions, for the record: the first live R-33.6 shadow replay ran green
from the new dispatch workflow (task #218, open since Jul 27, closed), and the external
heartbeat is signed up, integrated to ntfy plus email, and armed at the first watchdog ping
(task #203, closed). Suite at this commit is documentation-only relative to fdbbfe3.

## 2026-08-13: Session 70 (Opus). Congress leaving town is not upstream being late

ORDER S70, a calibration ruling under the docs/39 review program and the S68 parked ruling on
baseline seams, executed in an isolated worktree on `opus/s70-recess-baseline` off `origin/main`
at 86d48910, in two parts: S70-1 the publication gate and the volume alert, S70-2 the coverage arm
of the Monday digest, ordered by Fable after validating the first. Suite 1192 to 1215, zero
failures, verified green at the branch point first. No API
calls, $0. Nothing pushed, nothing dispatched, no flag flipped, no commit under `data/derived` or
`site/public`. The published `thresholds_sha` is byte-identical before and after
(`0291ebf5...f57d376`), because every constant that moved is an operating threshold and none of
them is in `instrument_fingerprint.LIVE_THRESHOLD_NAMES`.

THE DISEASE, ONE SENTENCE. Both the publication gate and the volume alert judged a day against
volumes from a regime the day was no longer in, and they did it against two different baselines.

THE TWO ARMS, FROM THE RECORD. `collect-2026-08-12.json` holds the first: "volume comparison
withheld on 2026-08-11 ... only 89 vs same-weekday median 215 (41% < 55%)", and the 2026-08-13
12:11Z assemble repeated it at 96 against the same 215. 96 is a normal deep-recess Tuesday. The
six trailing Tuesdays reached back through 07-28 and 08-04 into 07-21, 07-14, 07-07 and 06-30,
which were session Tuesdays running 220 to 253. Upstream was healthy while this happened: the
2026-08-13 collect manifest records `source_freshness` ok, age 4.26 hours, corpus through 08-12.
`collect-2026-08-10.json` holds the second, exactly as S68 parked it: `{"today": 6,
"trailing_median": 141.5, "anomalously_low": true, "collection_mature": true, "comparison":
"judged", "maturity_reason": "the focus day cleared the readiness gate"}`. Six statements cleared
the Sunday readiness bar, which is a same-weekday test, and were then measured against an all-days
median twenty-three times the Sunday norm. The order's diagnosis is confirmed on both arms.

THE MEASUREMENT. Counts come from the committed day records, `daily_lines[party].stats.statements`
summed over D and R, which is the count each day actually assembled from. Recorded baselines and
shares come from the readiness row each assemble manifest carries. The two held days wrote no day
record, so their readings are the frozen manifest literals 89 and 86.

| case | day | count | live baseline | live share | live verdict | S70 baseline | S70 share | S70 verdict |
|---|---|---|---|---|---|---|---|---|
| session Tuesday | 2026-07-21 | 232 | 250.0 (6w) | 0.932 | ready, quiet | 236.0 (6w) | 0.983 | ready, quiet |
| regime-step Tuesday | 2026-07-28 | 126 | 250.0 (6w) | 0.508 | FORCE-FINALIZED | 232.0 (6w) | 0.543 | ready, quiet |
| recess Saturday | 2026-08-01 | 3 | 9.5 (6w) | 0.421 | FORCE-FINALIZED | 8.0, unjudgeable | n/a | ready, withheld |
| recess Sunday | 2026-08-02 | 8 | 5.0 (6w) | 1.600 | ready, PAGED | 3.0, unjudgeable | n/a | ready, withheld |
| the Sunday page | 2026-08-09 | 6 | 7.0 (6w) | 0.857 | ready, PAGED | 3.0, unjudgeable | n/a | ready, withheld |
| the hold | 2026-08-11 | 89 | 215.0 (6w) | 0.414 | HELD | 137.0 (recent 3w) | 0.650 | ready, quiet |
| the second hold | 2026-08-12 | 86 | 185.5 (6w) | 0.464 | HELD | 156.0 (recent 3w) | 0.551 | ready, quiet |

Two counts that name the cost. Four days were force-finalized in the whole committed record
(2026-07-25, 07-26, 07-28, 08-01) and every one of them writes `degraded: true`; three were
weekends judged against single-digit baselines and the fourth was the July regime step. Of 31
collect manifests, 23 sent an ntfy volume page; after S65's maturity gate landed on 08-09 exactly
two pages were judged mature, and both of those were weekends measured against weekdays. The alert
has never once fired on a real incident.

THE SEPARATION THAT SET THE RATIO. The gate exists to tell a day that is still landing from a day
that has landed, and the record measures both populations directly. Still-landing: the fifteen
collect runs that metered their own day mid-morning read 1 to 5 statements, a maximum share of
0.0190. Landed: the nineteen judgeable readiness rows in the assemble manifests run 0.414 to
1.638. The two populations are separated by a factor of 21.8 and nothing lies between them.
READY_RATIO at 0.55 sat inside the landed population, above three of its nineteen members, so it
was guaranteed to misclassify landed days; 0.40 sits in the empty gap, below every landed
observation and twenty-one times above every still-landing one.

THE MECHANISM. `readiness.expected_volume` is now the single owner of "what should this day hold",
and `ops.volume_anomaly` reads it instead of computing a median of its own (docs/37 rule 1). The
baseline is the LOWER of a trailing six-week and a recent three-week same-weekday median. The
recent arm tracks a level drop within two weeks, so a recess day is not read as a half-landed
session day; the long arm caps it, so a single loud week cannot raise the bar, which is not
hypothetical: 2026-07-22 ran 377 against a 232 norm and the Wednesdays after it keep the long arm.
The recent arm must have a FULL window before it may lower the bar, because a median over one
observation is that observation. Below `MIN_JUDGEABLE_BASELINE` the comparison is withheld rather
than answered: the seven weekend baselines the live gate recorded run 5.0 to 11.0 statements, and
the recent arm puts them lower still, so one statement moves the share by five to ten points and
the ratio measures noise, not completeness. Withheld means the gate does not
block and the alert does not page, and both say so in words, so a withheld comparison never reads
as a healthy one. The dead-man that the floor would otherwise mute is restored as an absolute arm:
a matured day holding nothing pages whatever the baseline says, because the quietest day in the
record still held 2.

CANDIDATES REJECTED, EACH ON THE DATA. A three-week same-weekday median alone frees 08-11 but
raises the bar after a loud week: with the committed Wednesdays it puts 2026-07-29 at 147 against
336.5, a hold that the live six-week baseline of 248 never produced. Weekday-factor scaling of a
short all-days level (long-window weekday shape times the median regime ratio of the last seven
days) fails the case it was proposed for: on the morning of 08-12 only one recess weekday had been
observed, so the level estimator still reads 0.805 and 08-11 lands at 0.54, held. Explicit
regime-shift detection from a trailing all-days level change was rejected for the same reason plus
a cost: it needs its own thresholds and its own failure modes to earn what taking a minimum over
two nested windows already does. Lowering READY_RATIO alone, without touching the baseline, leaves
the alert arm reading an all-days median and does not stop the false pages at all. Shortening
BASELINE_WEEKS was rejected because the long arm is doing real work in the record.

CONSTANTS THAT MOVED.

| constant | owner | old | new | reason |
|---|---|---|---|---|
| `READY_RATIO` | `readiness` | 0.55 | 0.40 | 0.55 sits inside the landed population; 0.40 sits in the 21.8x empty gap |
| volume alert baseline | `ops.volume_anomaly` | trailing 14-day all-days median | `readiness.expected_volume` | the alert and the gate may not hold two ideas of normal |
| `RECENT_WEEKS` | `readiness` | new | 3 | tracks a regime level drop within two weeks; a median of three survives one odd week |
| `MIN_JUDGEABLE_BASELINE` | `readiness` | new | 20 | the recorded weekend baselines are 5.0 to 11.0, where one statement moves the share by five to ten points |
| `MIN_BASELINE_DAYS` | `readiness` | new | 2 | a median over one observation is that observation, not a norm |
| `MIN_LIVE_VOLUME` | `ops` | new | 1 | the absolute dead-man the withheld ratio would otherwise mute |
| `BASELINE_WEEKS` | `readiness` | 6 | 6 | unchanged; it is the cap arm |
| `MAX_WAIT_DAYS` | `readiness` | 2 | 2 | unchanged; the outer safety net stays |
| `LOOKBACK_DAYS` | `readiness` | 5 | 5 | unchanged |
| `MIN_PUBLISHABLE` | `readiness` | 1 | 1 | unchanged value, guard extended to the ready route as well as the forced one |
| `NULL_SERVICE_VOLUME_RATIO` | `config` | 0.4 | 0.4 | unchanged; only what it is measured against changed |

Manifest fields follow the measurement. `volume.trailing_median` becomes `volume.baseline` and gains
`volume.baseline_method` and `volume.judgeable`; the readiness row gains `judgeable` and
`baseline_method`. `readiness.ready` and `readiness.count`, the two fields `status_exports` reads,
are untouched.

WHAT THIS DOES TO THE 2026-08-13 STATE. Replaying the committed counts through the shipped selector
with days final through 08-10 returns `{"day": "2026-08-11", "forced": false, "reason": "ready"}`
at share 0.65, and the next pass returns 2026-08-12, also unforced. Two assemble runs fire per day,
so the backlog drains inside one day rather than sitting behind `MAX_WAIT_DAYS`.

TESTS. `tests/test_s70_recess_baseline.py`, fourteen fixtures built from the committed August
series and the frozen manifest readings: the two incidents are asserted still present in the
manifests they were written into; the held Tuesday is ready on the morning after and is what the
selector picks; the recess weekend is exempt rather than force-finalized; no day the live gate
published becomes a day this one holds, over the whole recorded August; the recess Sunday and
Saturday do not page and no day in the series pages; a dead weekday holds and pages; a dead weekend
pages on the absolute arm even though its ratio is withheld and is never published as an empty
page; the transport dead-man is asserted independent of the volume baseline by parsing
`run_collect.collect`; the loud session Wednesday keeps the long arm; and both arms are asserted to
return the same baseline, method and judgeability for every day in the series. Four existing
fixtures moved, all inside the seam being repaired and each for a stated mechanical reason: the
S65 fixture that asserted a PAGE for a Saturday holding three quarters of its Saturday norm now
asserts the quiet it should always have had, and is joined by a companion that collapses the same
Saturday against its own Saturdays and asserts the page and the hold together; the no-history
fixture moves its dead-man from a ratio that no longer exists to the absolute arm; the exact-shape
assertion follows the renamed keys; and the Y4 DRY fixture goes from 10 statements a day to 100,
because 10 is beneath the judgeable floor.

FOR FABLE, THREE ITEMS THAT ARE NOT THIS SESSION'S TO RULE.

1. The docs/23 section 7.3 health gate reads, literally: "the Monday owners-brief digest green, no
   open P0, the prior week's nightly symmetry audits clean, site current (yesterday's day
   published, `degraded=False`)". A force-finalized day fails it twice over. Every force-finalized
   day in the record writes `degraded: true`, so the parenthesis can never be satisfied; and
   force-finalize publishes at age two or more, so the newest published day is at least two behind
   "yesterday". The digest clause fails independently, because `ops.unattended_streak` breaks on
   `forced_finalize` or `degraded`: the 2026-08-13 brief already reads streak 0, red. Under the fix
   the days publish clean and unforced and the gate is satisfiable as written, so no amendment is
   required to hold Monday 2026-08-17. The wording question that remains is narrower: a day the
   gate legitimately holds for one day and then publishes ready at lag 2 is honest, undegraded, and
   still fails "yesterday's day published", while the pipeline's own ladder in
   `site.temporal_state` calls lag 1 `latest_complete` and only lag above 1 `publication_delayed`.
   Whether the gate should read against that ladder instead of against the literal "yesterday" is
   Fable's call.
2. R-36.5 loses two of its four inputs on regime-normal quiet days, as a consequence rather than a
   rule change. `NULL_SERVICE_CONDITIONS` is untouched, but on 2026-08-01 both `force_finalized`
   and `anomalously_low_volume` were true only because a 3-statement Saturday was judged against a
   9.5 Saturday median, and the party threads were held. Under the fix that Saturday publishes the
   quiet-day line, which is what the 8-statement Sunday of 08-02 and the 6-statement Sunday of
   08-09 already did: the record shows both posted normally. The fix makes the three weekends
   consistent rather than changing a policy, but it does move a live posting surface and Fable
   should say whether R-36.5 wants an absolute quiet-day input in place of the ratio input it just
   lost.
3. `READY_RATIO` and `NULL_SERVICE_VOLUME_RATIO` are now both 0.40, so for a judgeable day the gate
   and the alert are exactly complementary: every day that publishes normally is quiet and every
   day that pages is one the gate also held. That is coherent and it is a deliberate consequence of
   giving them one baseline, but it removes the band in which a day publishes AND warns. Raising the
   alert ratio above the ready ratio would restore that band and would move a constant that belongs
   to the R-36.5 rule, so it was not done here.

A finding recorded for the reader rather than acted on: `brief.coverage` carries a third
regime-blind baseline, each party's own trailing 14-day ALL-DAYS median at a 0.60 floor, and it is
the coverage input to the same Monday digest. It survives the recess only because weekend days drag
that median down alongside the weekday level. It was left alone because it is a health-gate input
and this order covered the publication gate and the volume alert.

### Session 70-2: the third baseline, and the Monday nobody could pass

FABLE'S RULINGS ON THE THREE ITEMS ABOVE, in session, 2026-08-13. R1, the docs/23 wording: AMEND,
landed in this commit. R2, R-36.5 on quiet weekends: ACCEPTED, constants untouched, the change
disclosed in this record. R3, the two ratios meeting at 0.40: ACCEPTED as coherent, the
publish-and-warn band deferred past the freeze, R-36.5 constants stay where they are. The paragraph
recorded above as "for the reader rather than acted on" was then promoted to the real work.

THE MONDAY DEFECT, MEASURED. `brief.coverage` scored the NEWEST symmetry report against a trailing
ALL-DAYS median. On a Monday the newest day-scoped report is SUNDAY's, where each party lands 0 to
6 statements, and the median it met was weekday-dominated at 55 to 95. Replaying the committed
symmetry series through that arm gives the same answer on every Monday the record holds:

| brief day | scored | D | R | verdict |
|---|---|---|---|---|
| 2026-07-20 | 2026-07-19 Sun | 0/82 = 0% | 2/55 = 4% | RED |
| 2026-07-27 | 2026-07-26 Sun | 3/95 = 3% | 0/68.5 = 0% | RED |
| 2026-08-03 | 2026-08-02 Sun | 4/87.5 = 5% | 4/58 = 7% | RED |
| 2026-08-10 | 2026-08-09 Sun | 0/78 = 0% | 6/55 = 11% | RED |

Four Mondays, four reds, none of them about the machine. docs/23 section 7.3 conditions every
scheduled flip on the Monday digest being green, so this arm alone made the gate unpassable from
the day it was written. Nobody saw it because S68-5 found the Monday digest had never been
delivered: the latin-1 header defect ate every send since the flag flipped. The first Monday digest
that can arrive is 2026-08-17, and it would have arrived carrying this.

THE FIX, AND THE HALF OF IT THAT IS INTERESTING. The baseline is now per-party SAME-WEEKDAY, taken
from `readiness.expected_volume`, the S70 owner the publication gate and the volume alert already
read, called once per party so the parties are still never pooled. That alone is not enough, and
the reason is the same floor S70-1 built: a per-party Sunday baseline is 1.5 to 4 statements, which
no ratio can carry, so on a Monday the newest day is unjudgeable however it is measured. Three ways
to report that, and only one survives this module's own load-bearing rule that a green means
MEASURED and healthy. Green-with-note reports green for a day nobody measured and breaks the rule
outright. UNKNOWN obeys the rule and still leaves the digest un-green every Monday, which fails the
gate for a machine that is working and teaches the owner that Monday-unknown is normal, rebuilding
inside the digest exactly the alert fatigue S70-1 removed from the volume alert. Scoring the newest
JUDGEABLE day obeys the rule at no cost: the number reported is measured and healthy, and the note
names the day it scored, that day's age, and the days it skipped with the reason. The third is what
ships. The stale-REPORTING guard is untouched and still fires when reports stop arriving, which is
the defect it was built for; `MAX_SCORED_AGE_DAYS` bounds the walk, and on a Monday it reaches
Friday.

THE DECISIVE WITNESS uses no projection at all. Replaying Monday 2026-08-10 from the committed
symmetry series through the shipped arm: GREEN, scored 2026-08-07, D 99/82 = 121%, R 66/55 = 120%,
with `2026-08-09, 2026-08-08 skipped, baseline under the 20 a ratio needs` written into the note.
The morning the live brief read RED, the fixed arm reads green on measured numbers and says which
day it measured.

THE RESIDUAL, STATED RATHER THAN HIDDEN. A one-party ingest break beginning on a Saturday is
invisible until Tuesday's brief. That is a property of weekends, not of this design: both parties'
weekend counts run 0 to 21 against baselines of 1.5 to 4, so no ratio can see it, and the old
all-days median did not see it either. It called every weekend RED whether a party had broken or
not, which is the same thing as not seeing it.

CONSTANTS THAT MOVED IN S70-2.

| constant | owner | old | new | reason |
|---|---|---|---|---|
| coverage baseline | `brief.coverage` | trailing all-days median of the newest report | per-party `readiness.expected_volume` on the newest judgeable day | a Sunday must be judged against Sundays, and a baseline of 1.5 cannot carry a ratio |
| `COVERAGE_WINDOW` | `brief` | 14 | 42 | the baseline is same-weekday now, and 14 calendar days holds two same-weekdays; 42 is `BASELINE_WEEKS` weeks |
| `MAX_SCORED_AGE_DAYS` | `brief` | new | 4 | bounds the walk for a judgeable day; Friday from a Monday, with one day of slack |
| `COVERAGE_MIN_SHARE` | `brief` | 0.60 | 0.60 | unchanged, deliberately: see the prediction below |
| `MAX_REPORT_AGE_DAYS` | `brief` | 2 | 2 | unchanged; still the stale-REPORTING guard |
| `MIN_MEDIAN_SAMPLES` | `brief` | 3 | 3 | unchanged, now applied to same-weekday observations |
| `expected_volume` return | `readiness` | | gains `observations`, `recent_observations` | coverage needs the sample count to keep its own stricter floor |

THE MONDAY 2026-08-17 PREDICTION, and it is not a green one. Assuming the branch pushes Thursday
evening, the gate drains 08-11 and 08-12 on Friday's two passes, 08-13 and 08-14 on Saturday's,
08-15 on Sunday's, and 08-16 on Monday's own run before the brief is built, since `_owners_brief`
is called after `assemble` in `run_assemble.main`. Days 08-11 to 08-16 are projected as each
party's median over its last three same-weekdays times that party's recess factor, measured from
2026-08-10, the one recess weekday the record holds: D 0.824, R 0.518. The projection's pooled
totals run 102 and 108 for 08-11 and 08-12 against the 96 and 86 actually observed, so it flatters
the arms rather than the reverse.

| arm | predicted | number |
|---|---|---|
| streak | GREEN | 32 consecutive days published through 2026-08-16; it HEALS, because a day published late but ready and unforced is a publish and leaves no hole |
| spend | GREEN | $0.05 MTD, $0.09 projected |
| coverage | RED | scored 2026-08-14, D 75/86.5 = 87% green, R 34/60.5 = 56% red |
| verifier_drop | RED | 13/20 = 65% over 7 days |
| reach | manual | monthly hand count |
| headline | RED: coverage, verifier_drop | |

Both reds are worth naming precisely, because neither is this order's to fix and neither is an
instrument artifact. Coverage is red on the R arm alone: R published 52% of its own same-weekday
norm on the one recess weekday measured, and the same-weekday baseline cannot adapt until three
recess Fridays sit in the recent window, which happens on 2026-08-31. Sweeping R's recess factor
through the shipped arm puts the break-even between 0.55 and 0.60, with D never falling below the
floor at any point in the sweep; the observed factor is 0.518. That is a true statement about R's
recess volume, so `COVERAGE_MIN_SHARE` was NOT moved to make it green: tuning a health floor to
clear a gate is how the one-party-ingest-break detector would be blinded. Verifier drop is red
independently and already reads red today at 8/12; docs/39 M5 named it and Session 69 recorded it
as a watch item, that the recess thins the denominator in exactly the weeks least able to bear a
threshold judgment. Fixing coverage was necessary and is not sufficient: as things stand the docs/23
gate pauses on 2026-08-17, which under its own wording is the system working.

R1 AS LANDED. docs/23 section 7.3's `site current` clause now reads against the pipeline's own
temporal ladder rather than against the word "yesterday": `site.temporal_state` resolves to `today`
or `latest_complete`, so the newest published day lags by at most 1, and that day is
`degraded=False` and `forced_finalize=False`.

TESTS, S70-2. `tests/test_s70_monday_gate.py`, eight fixtures: the Monday that read red reads green
on committed data alone; per-party weekend baselines are withheld while a weekday in the same
series is judgeable, so the floor is not muting everything; a one-party ingest break still reads
red on a scored weekday; the stale-REPORTING guard is untouched, so the judgeable walk did not
quietly become a staleness bypass; the walk stops at `MAX_SCORED_AGE_DAYS` rather than reaching for
a week-old number to dress in a green; coverage reads the S70 owner and keeps no median of its own;
the full 2026-08-17 gate replay asserts every arm and the headline; and the R-arm sweep pins the
break-even. One existing fixture moved: `_healthy()` in `tests/test_v2_build.py` grows from 8
consecutive days to 29, because a same-weekday baseline cannot be formed from eight consecutive
days, and the streak assertion that hard-coded 8 now reads the named constant.

## 2026-08-15: Session 71 (Fable). Two days behind and telling the truth; the ruling the fix does not make

Michael asked how the site looked. The answer, verified rather than assumed: the site is fine and
the instrument is honest. onscript.news serves the designed delayed state — newest reading
2026-08-12, "publication is 2 days behind," status page overall RED with publication lag 2d and
incident state open — while all eight of the day's workflow runs are green, spend is $0.0737 MTD
against the $8 line with the governor nominal, and Vercel is deploying faithfully (the committed
`site/public/index.html` on origin/main carries the same delayed title as the live page; the badge
and the site agree). The green-badge rule was applied and the tree read: `data/derived/days/` holds
08-14 and 08-15 but no 08-13, and assemble/post manifests, symmetry reports, and day pages all stop
at 08-12.

THE MECHANISM, from the 2026-08-15 evening assemble log (reproduce:
`gh run list --workflow "RUN B assemble"` → newest run → log):

    2026-08-13 not ready (only 107 vs same-weekday median 214.5 (50% < 55%) —
    upstream likely still landing) and only 1d old — HOLD, retry later

August recess volume against an in-session same-weekday median trips `READY_RATIO = 0.55`
(`pipeline/readiness.py`), so each recess day is held until `MAX_WAIT_DAYS = 2` force-finalizes it
degraded. No hole ever forms — that is the S65 design working — but every recess day publishes two
days late, forced and degraded, the site trails permanently, and the docs/23 §7.3 `site current`
clause (R1 as landed in S70-2: newest published day lags ≤1, `degraded=False`,
`forced_finalize=False`) can never read true. This is exactly the regime S70 diagnosed from the
08-10 false page; nothing new broke. The disagreement between the brief's streak 0 RED and the
status page's publication streak 23 is anchor semantics, not a contradiction: `brief.streak`
anchors at yesterday and asks "are we current," `status_exports._streak` counts the published run
ending at the newest published manifest. Both are defensible, the lag row sits beside the 23 on the
same surface, and the hole case is unreachable while force-finalize holds. Recorded as a naming
watch item under Article XVII; renaming a public health label is not a Friday drive-by.

WHAT THIS SESSION DID. Claimed S71 (highest across every ref: S70). In an isolated worktree
(branch `worktree-s71-recess-verify`, junctions replicated for raw/state/releases), merged
`opus/s70-recess-baseline` onto the origin/main tip (754c97bd, the 08-15 evening data commit):
clean ort merge, zero conflicts, merge commit 3c375318. The authoritative suite on the merged
tree: **1215 passed, 0 failed** (S68 baseline 1192 + S70's new fixtures), run as
`C:\ProgramData\miniconda3\python.exe tests\run_tests.py`. One caveat stated rather than hidden:
the worktree lacks the state-restored `data/reference/roster.json`, the site module said so loudly
at import, and the suite passed identically — the warning is the tested loud-but-not-fatal path.
The `opus/s70-recess-baseline` branch and its checkout at `polispeak-wt-s70` were not touched.

EXAMINED AND LEFT ALONE, with reasons. The brief's `verifier_drop` colors RED on 3/5 and 8/12
offered claims while the status face withholds a verdict under the S65 ≥30 floor; S69 and docs/39
M5 already hold this as a watch item and S70-2 declined to move it — it stands, because tuning a
health floor in the week it is inconvenient is the blinding S70 refused. The Democratic composite's
"deserve to know … first recorded in our corpus from Marsha Blackburn (R-TN)" was checked against
the epoch rules and is BY DESIGN: first appearance is measured corpus-wide, the launch threads were
symmetric in exactly this way, and the "in our corpus" qualifier is the S35 item-5 ruling shipped
as P2 v1.3 (`pipeline/llm.py`). No prompt, threshold, schema, flag, or public label changed in this
session.

THE PUSH WINDOW, corrected from S70's Thursday assumption. Pending at Friday evening: 08-13 and
08-14, with 08-15 completing overnight and 08-16 on Sunday. One held day drains per assemble pass,
two passes per day. Pushed before Saturday's evening assemble (~21:45 UTC), the drain runs
Sat 08-13, Sun 08-14 and 08-15, Monday-morning 08-16 before the brief builds — S70-2's Monday
table holds, streak heals green, days land ready and unforced. Pushed after that, Monday's brief
finds 08-16 unpublished and the streak arm reads RED on timing alone. Without the push the days
still drain — force-finalized, degraded, two days late each — which fails the gate's clean-day
clause instead. A Friday-night or Saturday-morning push is the difference between a Monday gate
that reads the machine and one that reads the calendar.

THE RULING THE FIX DOES NOT MAKE, filed as the day's one new errand. S70-2's own replay says the
08-17 digest reads RED even with the branch pushed: coverage red on the R arm alone (R at ~52-56%
of its own same-weekday norm — true recess volume, floor deliberately not moved, heals around
08-31 when three recess same-weekdays enter the window) and verifier_drop red on thin recess
denominators. The gate pauses, and under its own wording that is the system working. The
arithmetic that follows: 08-17 pauses, 08-24 almost certainly pauses, and seven dark features then
face at most six Mondays (Aug 31 – Oct 5), so concordance slips past its protected Oct 5 date even
in the good case. The options that keep S70's principle intact: accept the slip into the
post-freeze window, or amend docs/27 to allow a catch-up double-flip on a green Monday. Tuning
gate floors to green a Monday is the option already refused. Michael's call; on the bus.

WATCH ITEMS. (1) Nothing pages on publication lag: the site sat incident-open RED from 08-13 to
08-15 and the operator learned it by asking. The volume alert is the only pager on this path, S65
correctly muted its false weekend fires, and the only scheduled carrier of the streak number is
the Monday digest, whose first-ever delivery is expected 08-17 (S68-5). A lag pager is alert
design, S70's domain, deliberately not improvised here. (2) `vtask` derives its project from the
repo directory name, so a task filed from this worktree landed in project `s71-recess-verify`
instead of `polispeak` and was refiled with `--project`; worktree sessions must pass `--project
polispeak` explicitly — docs/37 candidate. (3) The status/brief streak naming seam, above.

Pass-2 annotation stands at 20/200; the app, guide, quick reference, and export path are untouched
by this branch, and per the Session 60 rule this record carries no label-space content.

This session did not push, deploy, dispatch, or post. The push remains task #272; the release
sequence remains docs/27; both remain Michael's.

### Session 71-2 (2026-08-18): the Monday verified, the seal that moved because the site healed, and the two-item gate

Michael pushed 1e095fa4 on 2026-08-16 at 05:46 UTC, before Saturday's first cycle. The weekend
is the witness that S70 read the world correctly. The drain landed on the S71 schedule: day
records, symmetry reports, day pages, and cards now exist for 08-13 through 08-16, and the
2026-08-17 evening brief reads streak GREEN, 37 consecutive days published through 2026-08-16 —
healed, ready and unforced, no holes. The Monday gate then paused on exactly the arms S70-2
predicted from committed data before those days existed: coverage RED on the R arm alone at
34/60 = 56% against a predicted 34/60.5 = 56%, scored day 2026-08-14 with the judgeable-day walk
naming what it skipped, and verifier_drop RED at 6/8 over 7d. Headline: RED: coverage,
verifier_drop. The pause is the gate reading recess truthfully; the ruling it forces is task
#279 and now governs 08-24. One delivery fact for the record: the morning digest send died on an
ntfy HTTP 429 and the evening send reports "sent" — the first Owner's Brief ever delivered
(run 32073219432). A 429 on the sole weekly send is a delivery-robustness watch item; it logged
loudly and the same-day retry existed only because Monday has two cycles.

Pass-2 landed the same evening. Michael exported at 23:34 local; the sheet was placed at
`evaluation/goldset/bundles/pilot/michael-pass2.answersheet.csv` (11,643 bytes). Raw counts,
code-computed (`Import-Csv … | Group-Object gold_class`, rerunnable on the two committed
sheets): pass-1 labeled message 155, nomenclature 27, procedural 14, biographical 3, private 1,
unknown 0; pass-2 labels unknown 132, message 27, procedural 17, nomenclature 14, biographical
6, private 2, with 198 of 200 classed, task B answered on 185, and a family id on all 200. The
message-to-unknown swing is the §8-disclosed correction landing (the model-versus-pass-1
dispute sat on message-against-unknown for 121 items); these are distribution counts, not
agreement metrics, and carry the single-rater provisional label like everything else in this
mode.

The tooling behaved like the constitution says it should. `goldset_seal.py verify` failed its
naive rebuild — universe fingerprint TRUE, seal hash FALSE — because the public-impact set
rebuilds from `data/derived/days` and the weekend drain grew that tree: the sealed sample and
the healing site share an input, and the tool's own split diagnosis plus `--as-of 36527f6`
(the N1 re-seal commit) verified the seal clean. Then `goldset_intake.py` refused the sheet
outright: SCHEMA VALIDATION FAILED on the two unclassed items, `cand:f699598058f21f94` and
`cand:ba818f1aff952c48`. Fail-closed held; no agreement number exists until the author labels
two items and re-exports. Pass-1 intake artifacts were archived to `intake/pilot/single-pass1/`
before any pass-2 intake write. Remaining on #216: two labels, one re-export, one intake run,
the triage sitting, then metrics under the mandatory label. Gate B still waits for a rater who
is not the author; nothing in this session changes that.

### Session 71-3 (2026-08-18): P1 assembled — the knife, the walk, and the first essay in the tree

Later the same day Michael finished pass-2 (200/200; intake ran clean; human-versus-model
surface-class agreement 61.5%, 77 class and 123 family flags queued) and called bullshit on the
family dimension: originating document clusters from memory across 200 near-identical windows is
retrieval work assigned to a human. The objection is upheld by the pilot's own data (family is the
noisiest dimension; `claim_supported`, the task family exists to serve, was rated on zero items by
both readers in both passes) while the underlying need is real (family gold grades the production
dedupe that makes cosigned-counts-once and every N-offices claim honest). Ruling options were put
to Michael: pilot family goes not-evaluated with a docs/35 §10 amendment, and any full-sample run
inverts the workflow to machine-proposed clusters with human pair-verification under a relabeled
provenance. His triage sitting shrinks to the 77 class disputes; family flags wait on the ruling.

P1 then went from stalled draft to publish candidate in one loop. Michael's knife, round 1 (on
the S67 receipts pull): kept "18 to 21 years old", cut four as names rather than messages. The
round-2 walk (script archived beside the assets; mirror direct, verbatim-cosign excluded,
docs/19 name-span strip index 117, plus a shadow rule dropping any 5-gram sharing >=4 tokens
with a cut phrase — 7 shadows dropped) surfaced 14 candidates at the 30-office bar from 36,914
statements walked. Round 2, "same knife, cut as read": kept "paid family and medical leave"
(33, 2021-W46), "the price of prescription drugs" (33, 2022-W32), "gun trafficking and straw
purchases" (32, 2022-W23). Final set: four phrases, three topics, both years, all >=30 offices.

The essay lives at `content/essays/self-audit.json` on this branch: the Jul 19 draft's prose
with the Aug 9 review's three edits applied (tightened lede A, "quietly", the September
power-position pointer), em dashes converted per the voice rule, twelve receipts (three per
phrase, twelve distinct members), all five standing labels, and a provenance block carrying the
estimator, window, both rerun commands, and the receipts method. The final neutrality read is
`p1-neutrality-round2.md` beside the assets: publishable pending Michael's voice pass and his
push. The voice pass happened in session the same day, on the full rendered text: approved
unchanged, byline and date confirmed. Two flags for him: the essays renderer escapes everything and has no figure block, so the
verified S67 chart ships in the assets rather than the page (a renderer extension is a separate
ruling); the byline is set to "Michael King" because `SITE_AUTHOR` defaults to "OnScript",
which is wrong for a first-person essay.

Suite: **1215 passed, 0 failed** with the essays surface live on real content for the first
time. One environment incident recorded for docs/37 candidacy: this session removed the
worktree's data junctions after Saturday's suite (reasonable-seeming cleanup) and today's first
essay-suite run, finding them gone, mkdir'd empty real directories in their place, failing g1
(vector store resolved inside the repo tree) and x11 (committed raw shard unreachable) — the
impostor dirs then read as "present" to the restore check. Lesson: a worktree's junctions live
as long as the worktree, never removed while further suite runs are possible; and "present"
must be verified as a junction, not as a directory.

S71-4/S71-5, 2026-08-19, same worktree, after the essay reached the morning render. S71-4
(pushed in b5afb811): the 2022 Flourish race ("House Representative Trigrams by Party over
Time," 2022-05-25, untouched since) became the essay's first receipt with a body line naming
it the audited artifact. Its 2026 sibling was then built for Michael's Flourish account:
`X:\onscript-data\drafts\P1-assets\flourish-race-c117.csv` plus upload README, content
five-grams over the C117 mirror with the essay's exact controls, deterministic symmetric
selection (top 12 per party by peak weekly distinct offices), apostrophe normalization and a
>=4-shared-token window collapse after v1 raced mojibake twins as separate bars. The original
stays untouched by rule; the sibling publishes as a new visualization. S71-5: viz-lab
exploration under Michael's order to treat glanceable visualization ambitiously. Three
findings made it cheap: day and phrase pages already wire per-page PNG cards into og:image
(essays fall back to generic `og.png`); `top_synchronized` entries already carry
`series`/`velocity`/`first_seen`, so adoption-curve renders need no new analysis; mirror
records already carry `member.state` and `member.chamber`. Four prototypes rendered from real
data into `X:\onscript-data\drafts\viz-lab\` (SOTU pulse, phrase trace card, state tile map,
essay OG card); the map walk independently reproduced the receipts number, 39 distinct D
offices for "18 to 21 years old" in 2022-W23 (20 states, 39 House 0 Senate), a second code
path landing on the published digit. The strategy memo `VIZ-EXPLORATION-2026-08-19.md` sits
beside them: site stays minimal, cards and off-site assets carry the viz weight, dimensional
joins (state/leadership/margins open; inferred identity never; caucus cohorts only by
explicit ruling plus the #110 agenda), r/dataisbeautiful US-politics posts are Thursdays-only
per community documentation (verify the sidebar at post time; Reddit is policy-blocked from
sessions). `data/derived/discipline.json` noted withdrawn; nothing in this exploration
touches it. No repo surface changed; the ruling task rides the bus; cards-v2 sequencing
belongs inside the #279 decision.

## 2026-08-19: Session 72 (Opus). The essays renderer learns figures, and links what it will not embed

The essays surface gained one optional field. An essay JSON may now carry `figures`, a list of
`{src, after_block, alt, caption, link?}`, and `pipeline/site.py` renders each one after the body
block at its index as `<figure class="essay-figure">` wrapping an `<img>`, an optional outbound
`<a>`, and an escaped `<figcaption>`. `src` is local by construction: it must read `figures/<name>`
naming one file inside `content/essays/figures/` (letters, digits, dot, dash, underscore; one of
.svg/.png/.jpg/.jpeg/.webp), so `https://evil/x.png`, `data:image/png;base64,x`, `../x.svg` and
`figures/../x.svg` all fail before anything opens a file. There is no iframe, no script and no
remote src anywhere in the block: the Flourish race is LINKED and what sits on the page is a
thumbnail this repository owns, because an instrument that imports someone else's JavaScript hands
its critics a tampering story for free. Feeds, sitemap and share cards are untouched — the copied
image files are deliberately not appended to `written`, which drives the sitemap, and no figure
reaches an Atom entry or an og:image.

The two failure modes are asymmetric on purpose. Malformed METADATA raises at load, before any
renderer sees it, because a typo in a hand-written file has only worse silent outcomes: a page that
quietly lost its evidence, or an arbitrary file copied out of the machine into the public tree.
That gate covers `src`, an `after_block` outside the body, missing alt text, and a link the scheme
whitelist rejects (a dropped outbound reference looks exactly like an essay that never had one). A
missing FILE is the opposite: it logs loudly at both the copy step and the render, skips that one
block, and leaves the page standing — the favicon rule, where optional chrome cannot cost the
render. The gate meets no legacy state (docs/37 §4): `figures` is new and optional, and an essay
without it renders exactly the page it rendered before. The one global change is three CSS rules
riding the shared shell onto every page.

Day-one content: `content/essays/figures/s19-weekly-overlap.svg` is the S1.9 weekly-overlap chart
committed byte-unchanged from the P1 assets (standalone SVG, viewBox present so the max-width rule
scales it, no external reference, no member name), and `race-2026-thumbnail.jpg` is the 2026
Flourish race thumbnail downloaded once and committed rather than hotlinked. `self-audit.json`
places the race after body[1] (the paragraph about the 2022 visualization still standing) and the
overlap chart after body[4] (the 75-of-105-weeks paragraph), captions copied verbatim from the
approved digits. Two deviations from the work order, recorded rather than quietly absorbed:
Flourish's thumbnail endpoint serves `image/jpeg` (1020x650, 63,671 bytes), so the file is
committed as `.jpg` rather than the ordered `.png`, because JPEG bytes under a `.png` name are a
false Content-Type; and the outbound link carries `rel="nofollow noopener"`, this file's convention
for every external href, rather than the order's bare `noopener`. Suite **1221 passed, 0 failed**
(1215 before the change), six new tests in `tests/test_s67_essays_and_clarity.py`: the real
committed essay built through the real build path with both real figure files, the four fail-closed
src refusals, the position/alt/link refusals, the missing-file skip-and-log, and an
additive-by-construction guard that deletes every figure block from the decorated page and asserts
what remains equals the undecorated page byte for byte. Nothing pushed; the work sits on
`opus/s72-essay-figures`. One item for Michael: Flourish's thumbnail is the frame at 2021-W27,
where nearly every bar is still zero — a mid-race frame would show the form better, and
regenerating it is an action in his Flourish account, not in the repository.

S72 postscript, same evening (Fable, orchestrating session). Figure 1's file was replaced
before any push: the Flourish auto-thumbnail was a near-empty 2021-W27 frame with
overlapping labels, so it was swapped for `figures/race-2026-w23.svg`, a static frame of
the 2022-W23 gun-package week rendered directly from the committed race CSV (values 39,
33, 27 leading; both parties present; the SVG states it is one frame of the animated
race). The essay's figure src, alt, and caption were updated to match; the jpg left the
tree. Task #285 remains open if Michael prefers a literal Flourish capture, which swaps
the file with no code change. Suite re-verified independently by the orchestrating
session after the swap.

## 2026-09-10: Session 73 (Opus). The cursor followed the newest statement and left holes behind it

The site stopped advancing on 2026-09-08. Publication lag reached 2, the last posted day was
2026-09-06, post manifests ended at `post-2026-09-06.json`, and every workflow run was GREEN
throughout. That is the whole difficulty: this failed by design, through skip-and-log, and its only
visible trace was one clause inside a withheld volume comparison.

Two things were happening at once and only one was a defect. The honest half: assemble's readiness
gate held 2026-09-07, a Labor Day Monday, on 20 statements against a recent three-week same-weekday
median of 130 (15 percent, under the 40 percent bar). That is the gate doing its job, and
`MAX_WAIT_DAYS` was always going to drain it.

The defect was two lines in `pipeline/deterministic.py`:

    days_present = sorted({s["published_at"] for s in statements})
    focus_day = focus_day or (days_present[-1] if days_present else util.product_day())

The focus day was the newest day present in the corpus. The congress-press mirror pushes every
morning around 09:30Z (`source_freshness.pushed_at` records it), so by either of the day's two
collect runs a handful of statements dated the RUN's own day had usually landed, and the cursor
followed them. It was a maximum with no memory of what it had already written, so the day in
between was vaulted over permanently: `build.build_derived` writes exactly one day record, for the
focus day, and no later run would ever come back for the one it missed.

The manifests are an unbroken record of it. Replaying `focus_day` across all 58 committed collect
manifests from 2026-07-12 to 2026-09-09 gives 27 same-day focuses and 13 skipped days. Of the nine
skips falling after the silence board was wired on 2026-07-29, ALL NINE are missing their board:
2026-08-03, 08-05, 08-13, 08-16, 08-21, 08-26, 08-31, 09-06 and 09-08. Nine skips, nine holes, no
exceptions. `collect-2026-09-09.json` carries the tell in words: focus_day 2026-09-09, alert
"upstream is still landing the focus day, -1 days old (only 1 vs recent 3-week same-weekday median
122 (1% < 40%))". A negative age is not a fact about upstream. It was the cursor announcing that it
had run past the calendar, and nothing was listening.

2026-09-08 is what makes this an incident rather than a cleanup. It is Congress's first day back
from recess, `data/derived/days/2026-09-08.json` has never existed in any commit, and its
statements are in the ledger: `normalize.in` moved 83,390 to 83,512 between the 09-08 and 09-09
runs. Also live and public: `phrases/top.json` was keyed to 2026-09-09 with zero rows, because the
run measured a day holding one statement. The site's fallback to the most recent rendered day kept
the hub from going blank, which is why nobody saw it.

A THIRD damage surface turned up in testing and was not in the work order. A day the cursor skipped
was never written by RUN A at all, so when assemble later published it, its read-modify-write
started from a bare `{"day": day}` and the record went out with no `legacy_unvalidated_metrics`. In
the era where that field exists, from 2026-07-29, the day records missing it are EXACTLY the days
the cursor skipped: eight for eight, 2026-08-03 through 2026-09-06. Eight published days carry an
incomplete public record.

THE FIX has two halves, because the mechanism and the class are different problems. `readiness` now
owns both decisions. `resolve_focus_day` clamps the focus day to the product day, which is by
definition the last New York day that is over, so a statement dated today cannot pull the cursor
forward; a corpus ending BEFORE the product day still governs, so a backfill or a stalled mirror is
untouched. That removes the mechanism but not the class: any run that does not happen, or any day
delivered late, still leaves a day unwritten, and a single-focus writer cannot notice. So the
writer stops being a cursor. `deterministic._sweep_unwritten_days` walks `readiness.sweep_window`,
the same five-day width and oldest-first direction as `select_target_day`'s publication walk, and
writes every judgeable day missing its record or its board.

The sweep is also the transition path this change owes its own damage, and it needs no operator
step. The raw mirror is immutable and holds the statements, so the first run after deploy finds
2026-09-08 unwritten, sees that it holds data, and writes it; 2026-09-06's board returns in the
same pass, both being inside the window.

Four guards, each of them a way the repair could destroy instead of fix. The focus day is not
swept, because `build_derived` owns it. A published day is never rewritten, through the same
`util.day_is_final` authority RUN A's own write guard consults, so the sweep cannot become a second
route to the defect that nulled 2026-07-12 and 2026-07-18. A day below `MIN_PUBLISHABLE` is never
written, because a gap is not a day and writing it would manufacture the empty page
`select_target_day` refuses to publish. A silence board is only ever CREATED, never replaced, so
filling a hole cannot edit a published day. A published day missing its deterministic half is
REPORTED in the manifest rather than repaired, since guard 2 forbids the repair and nothing else in
the pipeline would tell an operator the backlog exists.

Negative ages are now unreachable twice over. `ops.collection_maturity` floors the age at zero and
carries `future_focus_day` as its own field, so no alert can print "-1 days old" again, and
`run_collect` pages on the condition instead of burying it inside a withheld comparison. Flooring
cannot move a verdict: `waited_out` compares against a positive `MAX_WAIT_DAYS`, so a negative age
and a zero age fail it identically. `focus_cursor` and `day_sweep` now ride the collect manifest,
because a silent repair is the same failure as a silent skip.

NOTHING THRESHOLD-SHAPED MOVED. `READY_RATIO`, `MAX_WAIT_DAYS`, `MIN_PUBLISHABLE`,
`MIN_JUDGEABLE_BASELINE` and `LOOKBACK_DAYS` are untouched and no flag was added. The age-floor
question the work order raised turned out not to be an arithmetic error: `select_target_day`
measures age in PRODUCT days, and the product day is already yesterday, so a day is "0 days old" on
the first run after it ends and `MAX_WAIT_DAYS` of 2 finalizes it on the third calendar day.
2026-09-07 was held at age 0 on the 09-08 runs and age 1 on the 09-09 runs (the "only 1d old" in
the 23:28Z log) and force-finalizes at age 2 on 09-10. The unit is consistent everywhere, so the
lag is what `MAX_WAIT_DAYS` means rather than a slip. Documented in place; changing it is a
threshold decision and was left alone.

One clock per run, while the file was open. The cursor, the sweep window and the maturity age are
three readings of the same question and were sampled separately; `run_collect` now samples once and
passes it down, and `rebuild.py` freezes it across both determinism passes so the section 1.4.8
drill cannot fail over a midnight tick (docs/37 rule 5).

Suite **1242 passed, 0 failed** (1221 before), twenty-one new tests in
`tests/test_s73_focus_cursor.py`. The replay section runs on the real committed collect manifests
rather than fixtures: all 58 runs resolved again through the fixed resolver, none landing past its
product day, the run that orphaned 2026-09-08 resolving to it, and all 13 skipped days either
focused or inside a later run's sweep window. They assert the healed invariant against the live
tree rather than that a live artifact stays defective, so they keep passing as new days land and as
the backlog is repaired. The incident itself is reconstructed end to end: two consecutive runs with
day N's data landing between them, N written with real content despite never being a focus day. The
fixture is 240 documents deliberately, because the phrase engine's boilerplate cut is a
document-frequency share within (congress, party) and four carriers in a six-document corpus are 67
percent of that party: a smaller fixture builds an EMPTY ledger, and every "the day was written
empty" assertion would have passed for the wrong reason. `tests/test_w5_adversarial.py` gains
`sweep_published_day_rewrite`, because the sweep is a second route to a destructive class that had
only its first route covered.

PRODUCTION, OBSERVED RATHER THAN PREDICTED (Article XVI: read the record, not the run status). The
morning block landed at 15:23Z to 15:26Z while this session was open, and it did three things.
Michael's machine had intermittent DNS failure to github.com throughout, so every fetch was retried.

Collect focused **2026-09-10**, the run's OWN day, on ONE statement, and wrote it: a day record with
zero phrases, a silence board for a day that is not over, and `phrases/top.json` repointed to 09-10
with zero rows. The maturity line reads "-1 days old" again. The defect fired in front of the
session fixing it, which is the cleanest confirmation of the mechanism available. The same run
declined to refresh 2026-09-09, whose record was written on 09-09 from one statement while its real
statements have since landed (`normalize.in` 83,512 to 83,633), and left 2026-09-08 untouched for
the third consecutive day.

Assemble force-finalized **2026-09-07** at 15:24Z, exactly on the arithmetic above: age 2, forced,
degraded, 20 statements against a 131 baseline (share 0.153), `event: schedule`,
`unattended: true`, alerts "degraded" and "forced-finalize: upstream never filled". All three
assemble-observable null-service conditions came back true, so post wrote a null-service manifest
for the day and published no party thread. The hold, the force-finalize and the refusal to post a
hollow day are the ladder behaving exactly as designed; none of that was the defect.

So the publication lag is draining on its own and needs nothing from this branch. What tonight's
block does, however, depends on whether the branch is pushed first. The evening order is collect at
about 23:06Z then assemble at about 23:28Z. Unpushed, assemble reaches 2026-09-08, finds no day
record, creates one from a bare stub and publishes it: that record ships without
`legacy_unvalidated_metrics` and becomes the NINTH in the backlog, and its board stays missing.
Pushed before the evening collect, the sweep writes 09-08's record and board at 23:06Z and assemble
publishes a complete day twenty minutes later, while the same run refreshes 09-09 and keys
`top.json` to 09-09 with real rows instead of 09-10 with none.

THAT COMMIT ALSO BROKE THE SUITE, and the break was worth keeping rather than working around.
Rebasing onto it turned `test_s70_recess_baseline.py::test_no_regime_normal_day_in_the_committed_series_pages`
red: the census reads the LIVE day records, counts only PUBLISHED days, and asserted that not one
of them pages the volume alert. 2026-09-07 published at 15:25Z holding 20 statements against a 131
same-weekday baseline, so it pages, and it should: it was force-finalized because upstream never
filled it, which is the dead-man doing its job rather than the alert fatigue S70 set out to kill.
The assertion was right about alert fatigue and wrong about its population, which is docs/37 rule 3
in its mirror form: a property asserted over mutable live files must be one production cannot
legitimately violate. It now reads as containment, that a day may page ONLY if the record says the
gate force-finalized it, with the population taken from the assemble manifests. Verified
load-bearing rather than vacuous: six force-finalized days in the record, exactly one paging day,
and it is one of the six. Nothing in this session's change touches that path, and the proof is in
the diff, where the only line removed from `ops.py` and `readiness.py` together is the `if` that
became an `elif` inside `collection_maturity`, a function the failing census never calls.

THE SELF-HEAL HAS A DEADLINE, which is the one thing about this delivery that is time-sensitive.
The sweep reaches `LOOKBACK_DAYS` back from the focus day, so it can only repair 2026-09-08 while
that day is inside the window: a run whose focus day is 09-09 through 09-13 reaches it, and from
2026-09-15 it does not. Two separate clocks matter. The board comes back on any run inside that
window, whether or not the day has been published, because a missing board is only ever created.
The RECORD comes back only if 09-08 is still unpublished when the fix runs, since guard 2 refuses a
published day: once assemble publishes 09-08 from a bare stub, its record joins the eight that are
missing `legacy_unvalidated_metrics` and the backlog becomes nine. 09-07 was force-finalized on the
15:24Z run as recorded above, so assemble reaches 09-08 on the 23:28Z run tonight and the record is
saved by a push before tonight and the board by a push this week. Neither is an emergency; the
difference is one withdrawn-metrics block on one public day.

THREE ITEMS FOR A RULING, none self-authorized.

First, and larger than the incident that found it: every silence board ever written is UNSCORED.
All 34 carry `scored: false` and the note "no news baseline for this day", and
`data/derived/news_baseline/` does not exist in the tree at all. The GDELT pull that
`silence.build_day_board` reads has never produced a committed artifact, so the series is 34 empty
shells with nine holes in it. The missing boards are the smaller half of that problem. The docs/27
Monday flip for `FEATURES["silence_board"]` should not happen until the baseline job exists and
boards accumulate scored.

Second, seven board holes sit outside any bounded window: 2026-08-03, 08-05, 08-13, 08-16, 08-21,
08-26 and 08-31. The sweep reaches five days back by design, and widening it for a one-time repair
would turn a historical cost into a permanent daily one. Backfilling them is a script run against
production state, not a pipeline change.

Third, the eight published days with no deterministic half cannot be repaired by either existing
path alone. `run_assemble --day` restores composites but never writes `legacy_unvalidated_metrics`;
`scripts/regen_derived.py --force` writes the full deterministic record but blanks composites,
which is the clobber defect in manual form. The working sequence is regen with `--force` then
`run_assemble --day`, which momentarily leaves a published day composite-less and strands it there
if the second step fails. Eight published days is too many to run that on without a decision. The
alternative, letting RUN A add the one missing key additively to a final day, is safe in mechanism
but crosses the docs/23 section 7.5 R-C immutability line, and that line is not an implementation
detail to move.

Delivered on `opus/s73-focus-cursor`, seven commits, nothing pushed, no workflow dispatched, no flag
or threshold touched. Task #299 covers the review and push.

S73 postscript, 2026-09-15 (Fable, orchestrating session). The branch waited five days
unpushed. Outcome of the delay, recorded so the record stays honest: 2026-09-08's sweep
window closed on 09-13 and the day published on the pre-fix path as the NINTH incomplete
record (no legacy_unvalidated_metrics; #301's population is nine, not eight). The pre-fix
cursor fired same-day focuses again on the 09-11 and 09-14 runs but skipped no further
days; no new holes. The branch was merged onto the 09-15 origin tip (data-only commits),
the S70-census containment test re-verified against five new published days, and the full
suite re-run green by the orchestrating session before the push was re-requested.

## 2026-10-26: Session 74 (Fable). The freeze held, the instrument healed itself, and the pitch finally exists

Michael asked for the whole site's status and then for everything fixable to be fixed. The
status, verified rather than assumed: the live site is current and in its healthy "Today"
state; the streak is 106 consecutive days published through 2026-10-24; spend is $0.20 MTD
against the $8 line; the 10-25 brief reads RED on coverage (D 31/74 = 42%, campaign-season
volume) and verifier_drop (3/7, thin), both honest regime reads, neither an instrument
defect. The October 7-8 upstream outage (zero statements collected 10-07; unauthenticated
api.github.com 403s on the mirror check 10-08, dead-man paged correctly) resolved WITHOUT
intervention: upstream resumed, the 5-day lookback backfilled 10-07 through 10-09, and the
streak never broke. Zero code commits have landed on origin/main since 2026-10-08 — the
Article VIII freeze (Oct 15 to Nov 10) has been honored completely, and in the 18 days
before it, nothing was pushed either. The shelf is unchanged since launch: three features
released, seventeen dark, zero flips ever taken; concordance missed its protected Oct 5
date; the whole feature and editorial calendar now resumes post-freeze (first flip window
Mon Nov 16). Reach, hand-counted via the public Bluesky API (app.bsky.actor.getProfile,
2026-10-26): house 2 followers / 7 posts, blue 6 / 214, red 8 / 192 — sixteen followers
against roughly four hundred posts. Every Dec-15 kill criterion currently reads "park";
the instrument itself is the counterargument, and distribution remains the whole gap.

What "fix everything" lawfully means inside the freeze: nothing on the pipeline. The two
latent fixes — the unmerged opus/s73-focus-cursor branch (#299 closed without a merge;
the Sep-10 defect class is still in production code) and the unauthenticated upstream
fetch that caused the 10-08 rate-limit failure — are filed together as task #343, first
post-freeze acts. What was actually done today is the freeze's own scheduled work: the
Nov-12 retrospective pre-pitch master email now sits in Michael's Gmail drafts ("The
instrument that froze itself before the election"), with a five-outlet shortlist and
per-outlet angles at X:\onscript-data\drafts\PITCH-SHORTLIST-2026-10.md (task #322, open
since before this session, remains the send errand — the sends are his); and the P7
retrospective skeleton is drafted at X:\onscript-data\drafts\P7-retrospective-skeleton.md
per the docs/27 §6 "drafted during freeze" row, carrying its binding honesty constraint up
front: the October registration wave never ran, so election-week claims are descriptive,
labeled as such, with the freeze itself as the only legitimate before-the-fact fact.

This record is committed on a local branch and deliberately not pushed: a push deploys,
and the freeze means quiet. It rides to main with the #343 bundle after Nov 10.

### Session 74-2 (2026-11-11, Opus): the instrument did not heal itself; it went dark on Oct 28

Correction to the record above. On 2026-10-28 GitHub moved `ubuntu-latest` to Ubuntu 26.04,
which has no setup-python 3.12.10. From that day every workflow failed at setup, so the last day
published on schedule was 2026-10-27. Election week went unmeasured while it was happening, and
"the instrument healed itself" was true only through Oct 27. The freeze and the outage overlapped,
which is why nobody acted: a push was barred, and the dead-man pages read as freeze noise.

Repair, in order. `POSTING_ENABLED` was set false (14:32Z) before anything moved, so no backfilled
day could post. Commit 0d445069 pinned all seven workflows to `ubuntu-24.04`. One dispatched collect
(run 43046243414, green, 90,290 records through 11-11) ingested the whole gap. Then
`run_assemble --day` assembled each missing day oldest-first, one at a time: 10-28 through 11-04
and 11-06 through 11-10, all dispatched. The 18:49Z scheduled pass took 11-05. All 14 have a day
record and an assemble manifest, `degraded: false`. Every RUN C post was a dry run ("posting
disabled"), and no post manifest holds a root URI, so each day can still be posted for real later.

Two honest marks the backfill left on the record:

- **The deterministic half is missing on 10-28 through 11-09.** No RUN A wrote those days, so
  assemble's read-modify-write started from bare stubs. Thirteen more published days now lack
  `legacy_unvalidated_metrics`, the class `deterministic.py` already names as S73-open with no
  one-command repair. Running the S73 sweep before assembling would have reached only five of them;
  the outage was longer than `LOOKBACK_DAYS`. Completing them is still a decision about published
  records.
- **Election Day was published below readiness.** 2026-11-03 carried 25 statements against a
  same-weekday median of 80 (31% < 40%). The gate would have held it and force-finalized it after
  two days. The explicit `--day` bypass recorded it as an ordinary day (`readiness: null`,
  `forced_finalize: false`). The manifest is not rewritten. The census test now replays the gate's
  own verdict for gate-bypassed days.

The backfilled manifests carry `event: workflow_dispatch`, `unattended: false`, so the unattended
streak correctly breaks at the outage instead of laundering it.

### Session 74-3 (2026-11-11, Opus): #343 applied

The S73 cursor branch is merged, and RUN A now sends the Actions token to api.github.com only
(`util._base_headers`, exact-hostname match, tested against look-alike hosts). Two real-history
tests met the outage. The S73 reachability invariant now separates an outage, where no collect ran
within `LOOKBACK_DAYS` after a day, from a cursor skip, and it pins the one outage (10-28..11-04) so
a new one cannot pass silently. The S70 paging census admits gate-bypassed days the gate would have
held. Suite 1247 passed, 0 failed.

### Session 74-4 (2026-11-12, Opus): ruling #392, posting back on, backfilled days site-only

Michael accepted the recommendation. The 14 backfilled days (10-28..11-10) stay site-only, and
posting resumes with the first scheduled day, 2026-11-11. One hazard had to close first. RUN C
posts whatever `assemble-latest.json` names, and it also runs after a no-op assemble. That day was
2026-11-10, a backfilled day, so flipping the flag alone would have posted it on the next no-op pass.
`post_bluesky.WITHHELD_DAYS` pins the 14 days. They are held as a symmetric dry result with no
network and no page (`tests/test_s74_post_withheld.py`, which also proves 2026-11-11 still posts).
The guard was pushed before `POSTING_ENABLED` went back to `true`.

Outcome (2026-11-13 ~15:40Z): POSTING_ENABLED=true at ~15:37Z. Because posting was still off when 2026-11-11 assembled, it was repair-assembled (run 43454462629). `repair_safe_manifest` kept `event: schedule, unattended: true`, so the streak held at 1/3. RUN C 43454841492 posted both threads, symmetric and verified on the public Bluesky API: blue 2 posts, red 4 posts. The first live posts since 2026-10-27.

### Session 74-5 (2026-11-13, Opus): the essay backlog staged; the record corrected where staging caught it

Michael ruled that the pitch needs no rewrite, now that the outage gap is closed, and asked for the
essays to be generated and staged in his voice, ready to publish. P2 through P9 were drafted in
parallel. Each draft took Michael's published P1 as the voice reference, its numbers only from
committed results or scripts that were run, and its receipts by rule. Each was then read cold by an
independent Fable reviewer, as docs/27 requires for P4, against Constitution neutrality and the P1
bar. Every review edit was applied. The packages sit at X:\onscript-data\drafts\staged\<piece>\.
Nothing was published: an essay goes live only when its JSON lands in content/essays/, and that act
is Michael's.

What staging changed:

- **P2** is retitled "Who Says the President's Name". It is a press-release-only claim, because on
  the Congressional Record it held in 8 of 14 years. Three numbers from the old draft could not be
  sourced and were cut.
- **P3** is scoped to the registered null on the vocabulary's timing. The planned "Friday Night Dump
  is dead" headline did not survive reading the matches.
- **P5** stays conditional. Its first pre-registration failed review because the placebo anchors
  cancelled algebraically, so it was redesigned before any hash. The earliest honest date is about
  February 2027.
- **P6** is held. The planned "recent, not timeless" rests on one cycle, and an unregistered
  odd-year check points to a season rather than an election. It needs a ruling.
- **P7** carries the outage plainly, with 25 rule-picked member receipts from
  `phrase-evidence.json`.
- **P8 and P9** are staged for December. P8 must follow P4 and the P1 correction.

A correction to the published P1 is staged, not applied, at X:\onscript-data\drafts\staged\P1-CORRECTION\.
Its S1.4 power-position sentence cites a card that the within-lane revalidation superseded.

Record fixes committed here: the docs/13 errata E-1 to E-4 (S1.6's 2014 cycle; S4.4's lanes, its
40 forms, and its scope; the stale S1.4 and S1.10 cards; why pre-rewrite SHAs do not resolve);
the S4.4 registration committed byte-identical with its single-lane check; the docs/20 S1.6
erratum; and explanation text for two new essay labels.

**Corrections to Session 74-2 above** (found by the P7 staging and review):
- "Every run failed from 2026-10-28" is imprecise. Seven runs succeeded on Oct 28 before 18:35Z,
  and the failures began that evening.
- "25 statements against a same-weekday median of 80 (31%)" is a replay over today's counts. The
  baseline the live gate would have used is not in the committed record, and the scheduled
  manifests show live baselines running higher. The honest statement is "at most about 31 percent".
  The S74-3 census-test rationale carries the same replay. Its conclusion holds, because the gate
  would have held a share that low.
- "A push was barred" overstates Article VIII. The freeze locks prompts, thresholds and the code
  that measures, and it allows a verified defect fix with public notice. Pinning the runner image
  touches none of those. Nobody acted because nobody recognized the outage as one until after
  Nov 10. That was our misreading, not the freeze.

### Session 74-7 (2026-11-20, Fable): the calls, by delegation

Michael delegated the open decisions ("make the calls"), asked for building to go to a builder
session, and set two aims: the site must say exactly what it can support, and the essay backlog
must start publishing. These rulings stand until he reverses one. Each is reversible by a single
commit unless marked otherwise.

- **R-74.1, record fixes and P1 correction: released.** The S74-5 errata, the S4.4 registration,
  the essay archive links and correction 8 (the self-audit power-position paragraph, minor) were
  pushed as `5d273372`. Task #397 closed.
- **R-74.2, the outage is a logged correction.** Correction 9
  (`corr-2026-11-11-runner-image-outage-backfill`, major) names all fourteen days. The existing
  day-page banner now links it from each one, so the days are marked for what they are on the
  page and not only in the manifests. Run counts were verified against the GitHub API: first
  failure 2026-10-28T23:21Z; 78 failed, 26 skipped, none green until 2026-11-11T14:51Z.
- **R-74.3, publication order and dates.** P7 Mon Nov 23; P2 Wed Nov 25; P4 Tue Dec 1; P3 Thu
  Dec 3; P8 Tue Dec 8; P9 Tue Dec 15. Publication is by date gate: an essay whose date is in the
  future is not loaded, so all six are committed now and each appears on its date in the daily
  render with no further act. Removing a file cancels its publication. The repository is public,
  so a committed essay is readable in the repo before its date; that is accepted and is not an
  embargo breach, because no outlet has been promised exclusivity.
- **R-74.4, P3 runs in its scoped form.** It claims the registered null on the vocabulary's
  timing and says the test cannot speak to offices' own retractions.
- **R-74.5, P6 does not publish.** "Recent, not timeless" rests on the 2016 cycle alone, and the
  odd-year check that suggests a season was run without registration on data already seen. It
  cannot be registered after the fact. The seasonal-tightening claim is registered for
  out-of-sample data as S1.6a, beside S1.10a, and is decided on the 2027 odd-year window. Until
  then S1.6 stays REFUTED with erratum E-1 and no essay.
- **R-74.6, P5: the S1.10a registration is committed and hashed now** (revision 3, sha256
  `67c364fd...cb0bc`), after a search of the private evidence drive for any earlier spring or
  summer computation. C1 runs after the commit. The piece publishes only if C1 confirms and the
  2026 cycle passes after 2027-02-16.
- **R-74.7, P7 keeps `party-asymmetric`.** The counts it reports differ by party; the label says
  the method does not.
- **R-74.8, #301: the 21 days get their deterministic half by an additive repair.** A dedicated
  tool writes only `legacy_unvalidated_metrics`, computed by the same `build.day_record` the
  sweep uses, into each published day record that lacks it. No other byte of the record moves, no
  composite is regenerated, and each repaired record's manifest is stamped with the repair. The
  block is not rendered, so no published claim changes. The silence boards for 10-28 through
  11-04 are built by the same session.
- **R-74.9, no flip on Mon Nov 23.** The unattended streak restarted on Nov 11, and the first
  post-outage week should run without a feature change. A flip packet for Mon Nov 30 is
  commissioned; concordance is first in line as the date docs/27 protected.
- **R-74.10, the pitch (#322) is not sent by a session.** Michael asked on Nov 11 to be told
  before any pitch goes out, and the sends carry his name to people. The Gmail draft gets the
  five fact fixes and the live P7 link once P7 is up; the sends stay his.
- **R-74.11, Congress turnover.** A read-only audit of the 2027-01-03 switch to the 120th
  Congress (roster, date-effective denominators, caucus sizes, the ledger's congress key) is
  commissioned now, so fixes land in December, well before the turnover.

### Session 74-8 (2026-11-21, Opus): builder for work order S74-8; one package stopped on its own check

Work order `X:\onscript-data\drafts\staged\WORK-ORDER-S74-8.md`, issued by Fable under
R-74.1..11. Everything below is **committed locally on `s74-343-hardening` and unpushed**; the
issuing session reviews and pushes. Commits were made in the order A, D, B, E, because Package B's
P9 edit cites the file Package D commits and the D freeze commit has to stand alone.

- **A, the essay date gate (R-74.3), `9e93f906`.** `pipeline.site.load_essays` drops any essay dated
  after the product day (`util.product_day()`, injectable through `essay_gate_day` and a
  `product_day` parameter). A gated essay has no page, index row, sitemap entry, nav link or copied
  figure. `load_essays` is the only reader of `content/essays` (a test asserts it), so the gate covers
  every surface; the Atom feed and the API exports never read essays. A date that is not YYYY-MM-DD is
  never due. Figures on gated essays are still validated at load. Because the product day is the prior
  New York day, an essay first appears in the render on the morning after its date.
- **D, the S1.10a freeze (R-74.6, #396), `269ca50c`.** The unseen-data search ran first, read-only,
  over `X:\onscript-data` `evidence`, `drafts` (excluding `staged\P5`), `reviews`, `academic` and
  `historical-probe`: `*.json`, `*.csv`, `*.txt`, `*.log`, `*.py` for "bipartisan", the other six
  frozen phrases, "S1.10" and "s1_10"; the same trees for "bipartisan" within 60 characters of a
  season or month word; and file names for s1_10, season, bipartisan and autumn. Hits outside P5:
  receipt URLs and release titles that contain "bipartisan"; P8 and P9 scripts and outputs that
  read the committed S1.10 result (`revalidate_s1_4_s1_10.json`, 90-day pre-election windows);
  one prose line in the S4.4 verdict JSON; 9,352 files in `academic\raw\grimmer-senate`, which are
  raw 2005-2007 Senate release texts, not computations; zero files in `historical-probe` and
  `reviews`. No computation of bipartisan-language rates outside Aug 6..Feb 6 was found. The
  registration is committed byte-identical (sha256 `67c364fd...cb0bc`) with
  `scripts/search/s1_10a_autumn.py`, which now refuses any registration whose bytes hash otherwise.
  C1 was not run. The file's own `revision` field reads 2; R-74.6 calls the same bytes revision 3.
  The S1.6a registration (R-74.5) is drafted, not committed, at
  `X:\onscript-data\drafts\staged\P6\s1_6a-registration.json`.
- **B, the six essays (R-74.3, R-74.4, R-74.7), `b0ba2489`.** P7 2026-11-23, P2 2026-11-25, P4
  2026-12-01, P3 2026-12-03, P8 2026-12-08, P9 2026-12-15, with six figures. P5 and P6 are not
  committed. Edits were applied by script (`X:\onscript-data\drafts\staged\S74-8-B\apply_s74_8_b.py`),
  mirrored back to the staged JSON, and listed at the end of each piece's `receipts.md`. P7 no longer
  says the day pages carry no notice: it says each links correction 9, and it cites the corrections
  page. P2 says the first essay left the power-position question open. P8 says the launch essay was
  corrected on November 20, cites correction 8 and erratum E-1, keeps S1.6 REFUTED, and says the
  seasonal reading will be tested only on 2027 data and is not a finding. P9 says S1.10a has its own
  committed pre-registration and cites the freeze commit. P3's provenance line says the registration
  is committed in `85ec804f` and public. P4 no longer refers to P1, so only its date changed. P7's
  "it did not" ship within seven days of the election stays true: the computed lag is 20 days. All
  seven essays load on their dates and not the day before; every figure resolves;
  `python -m pipeline.redact --check content/essays` is clean (SVGs are not scanned by it; their text
  nodes pass `privacy.redact` unchanged); no em dash; every commit-like token resolves.
- **C, the deterministic-half repair (R-74.8, #301): STOPPED at its pre-trust check. Nothing was
  written and no tool was committed.** Recomputing `legacy_unvalidated_metrics` with
  `build.day_record` for the 84 published days that already carry it matches the committed block on
  4 days (2026-08-09, 11-17, 11-18, 11-19) and differs on 80. On every one of the 80 the committed
  block counts fewer statements than a recomputation does now (4,827 against 8,697 D+R statements in
  total). Examples, D/R statements committed against now: 2026-10-27 29/22 against 66/34; 2026-11-10
  62/35 against 89/49; 2026-11-16 48/40 against 60/42. The block is a snapshot of the first RUN A
  over a day that was still landing, so no recomputation now writes the block production would have
  written. `data/state` could not have been used either: its `ledger.json` and `statements.jsonl.gz`
  date from 2026-07-12 and 2026-07-10. The recomputation used the committed `discipline.json` series,
  which is the only input the block reads. The day count also differs from the order: 35 published
  records lack the key and carry no top-level discipline (2026-07-11, 07-13, 07-19, 07-27, 07-28,
  08-03, 08-05, 08-13, 08-16, 08-21, 08-26, 08-31, 09-06, 09-08, 09-13, 09-15, 09-24, 09-28, 10-07,
  10-11, 10-20, 10-25, and 10-28 through 11-09), and 15 more from 2026-06-30 to 07-26 carry the
  pre-R-36.3 top-level shape. The order expected 21. The silence boards for 10-28 through 11-04 were
  not built under the same stop. No public surface reads them: the silence page and The Void render
  only under `FEATURES["silence_board"]` and `FEATURES["awards"]`, both False; the files would be
  public only as committed JSON. A ruling is needed: accept a block computed from today's counts, and
  label it so, or leave the days held.
- **Suite:** 1,251 at handoff; 1,259 after A and D; 1,262 after B.

Open for the issuing session: the one-day appearance lag of the gate against the R-74.3 dates; the
Package C ruling; correction 9's text ("lack the legacy metrics block", "silence boards were not
built"), which stays true while C is stopped; P9's freeze-commit receipt URL resolves only once
`269ca50c` is pushed with its SHA unchanged.

### Session 74-9 (2026-11-21, Fable): two rulings revised on the builder's evidence

- **R-74.8 is withdrawn. Task #301 closes with no repair.** The builder recomputed the
  deterministic block for the 84 days that have one. It matched the committed block on 4 and
  differed on 80, always upward (4,827 D+R statements committed against 8,697 today). The block
  is written once, on the first RUN A over a day that is still filling in, so it is a first-pass
  snapshot and not a function of the final corpus. Writing a recomputed block into a published
  record would put numbers there that production never wrote. The 35 records without the block
  stay as they are, and the key's own name, `legacy_unvalidated_metrics`, is accurate. It
  is rendered nowhere. Correction 9's resolution, which promised the repair, is amended in place
  with a dated note. The silence boards for 10-28 through 11-04 remain unbuilt; no public
  surface reads them, and they are a precondition of the #300 flip, not of anything live.
- **R-74.3 is amended: the essay gate compares against today in New York, not the product
  day.** The product day is yesterday, so the first build of the gate would have published each
  essay a day after its date.
- R-74.6 called the registration "revision 3". The file's own field reads 2; the bytes and
  the sha256 are the ones reviewed. The hash is the identity.
- C1 for S1.10a runs only after freeze commit `269ca50c` is public.

### Session 74-10 (2026-11-21, Fable): S1.10a ran and was refuted; P5 does not publish

With freeze commit `269ca50c` public, C1 ran: the registered autumn criteria held in 8 of 12
years against 11 required (below summer 10, below spring 8). REFUTED, recorded in docs/13. P5
is withdrawn and task #396 closed. P9, dated Dec 15 behind the gate, now buries the reframe
beside the theory it replaced, with the numbers. The first design of this registration could
barely have failed; the reviewed one failed on data nobody had looked at. That is the whole
case for the review step.

### Session 74-11 (2026-11-21, Opus): builder for work order S74-11, the 120th Congress turnover

Work order `X:\onscript-data\drafts\staged\WORK-ORDER-S74-11.md`, implementing
`X:\onscript-data\drafts\staged\AUDIT-120th\REPORT.md`. Everything below is **committed locally on
`s74-343-hardening` and unpushed**, one commit per package; the issuing session reviews and pushes.
The audit's simulations were re-run before use (`sim_roster`, `sim_render`, `sim_nomen`,
`sim_readiness2`) and reproduced their outputs; after P1 `sim_render.py` fails on `len(None)`,
because the count it printed is no longer reachable.

- **P1 (F1, F5), the caucus denominator, `0e9797f3`.** `pipeline.denominators` gives a roster
  snapshot a horizon: the earlier of a provenance `valid_through` and the day before the scheduled
  end shared by the House intervals open on the retrieval date; 2027-01-02 for the committed file
  (rev `4458244`, retrieved 2026-07-27). Past it `eligible_offices` returns None, and
  `eligible_count` and `daily_measures` return `denominator_state: "roster_horizon_exceeded"` with no
  count. `office_share` is the one place a count-of-eligible share is computed; a count above its
  eligible set is refused there (`count_exceeds_roster`). Every caller renders the bare count when
  the state is refused: receipts strip, party columns, peak-day evidence, methodology table (with a
  note), share cards, the Unison caucus line and `awards.json`. The awards page no longer falls back
  to the corpus-proxy caucus. Method version `date-effective-denominators-v2`. The real renderer
  printed "40 of 32 (125.0%)" and "of 31 (145.2%)" for 2027-01-04; it now prints no fraction (a test
  builds the committed 2026-11-18 day page re-dated to 2027-01-04). On the committed roster every day
  from 2025-01-03 to 2027-01-02 seats 430 to 434 voting House offices and 98 to 100 senators.
  **F5:** the eligible set now includes the seated nonvoting offices (3 D, 3 R), because every
  numerator divided by it counts them; `voting_caucus_offices` stays beside it, and
  `observed_publishing_offices` is restricted to the eligible set with off-roster authors counted in
  `observed_offices_outside_roster`. Measured on the raw mirror, published days 2025-01-03 to
  2026-07-09, unit distinct offices per party-day (550 D and 545 R party-days): delegates were
  counted in the numerator and excluded from the denominator on 328 D and 276 R days, mean 0.89 D and
  0.66 R offices a day, maximum 3; off-roster authors appeared on 2 D and 2 R party-days in all. The
  other fix, taking delegates out of every numerator, would move phrase counts and the three-office
  floor, and was not taken. **Builder:** `scripts/build_date_effective_roster.py` reproduces the
  committed file **byte-for-byte** from rev `4458244` with `--no-valid-through` (1,565 offices,
  6,869 intervals; both source sha256 match the provenance). It matches the X8 transformation
  exactly, including one semantic defect: X8 ignored `party_affiliations`, so a mid-term party switch
  is not honored. In the window that is one office, K000401 (Kiley), recorded Independent for the
  whole 119th term although the source has him Republican until 2026-03-08. With
  `--split-party-affiliations` the R denominator is one higher on each of the 429 days from
  2025-01-03 to 2026-03-07. Not changed. **A refresh to today's upstream head** (`a263880`, fetched
  2026-11-21) would move seated voting offices on 2026-11-21 from D 257 to 259 and R 269 to 271. Of
  the 160 days from 2026-07-27 to 2027-01-02, 124 would have a different denominator (80 of them
  published, 2026-09-01 to 2026-11-19): D +1 on 09-01 and +2 from 09-02 (B001328 Blair, W000832
  Wahab, absent from the July snapshot); R +1 on 11-03 and +2 from 11-04 to 12-14 (the snapshot ends
  both H001104 Husted and M001244 Moody on 11-03; upstream extends Husted to 12-15 and re-seats Moody
  from 11-04), +1 from 12-15. The upstream head still ends every open House interval on 2027-01-03,
  so a refresh today does not move the horizon; the 120th needs a refresh once upstream lists it.
  `test_x8`'s revision pin is now a provenance-shape check. Suite 1,262 to 1,271.
- **P2 (F2), nomenclature, `3a624a8e`.** `nomenclature.judging_congress` falls back to the highest
  committed verdicts table at or below the requested Congress, never a later one. A fallback verdict
  carries `verdicts_congress` and `verdicts_fallback_for`, and the classifier provenance carries
  `verdicts_congress`; a verdict from a Congress's own table is byte-identical to before.
  `nomenclature_build.CONGRESSES` derives its upper bound from `util.congress_for_date(today)`
  (113 to 119 today). Measured with the audit's `sim_nomen.py`: phrases tagged on 2027-01-02 that
  classify as message on 2027-01-04, 7,212 of 9,418 before, 0 of 9,418 after. Building verdicts-120:
  `python -m pipeline.nomenclature_build --congresses 120` once govinfo BILLSTATUS publishes the
  congress-120 bulk files (the fetch stops loudly before then), scanning
  `data/state/statements.jsonl.gz`; no verdicts table is written below 1,000 congress-120
  statements. Suite 1,275.
- **P3 (F3), the minimum stratum size, `db3882a8`.** `PhraseEngine._df_share` skips (congress, party)
  strata below `BOILERPLATE_DF_MIN_DOCS` (40); the value and its fingerprint entry are unchanged.
  `phrases.METHOD_VERSION = "phrase-ledger-v2"` is registered in the fingerprint at its owner, the
  pattern of the cosigned fix. A registry test now fails if any name in `LIVE_THRESHOLD_NAMES` is
  read by no pipeline module. **Measured** over the raw mirror, months 2025-01 to 2026-07, through the
  production `normalize.normalize_records`, one engine build with `_finalize` run with and without the
  minimum (75,989 statements; strata 118-D 31, 118-R 36, 119-D 44,460, 119-I 360, 119-R 30,937): the
  ledger goes from 284,212 to 284,301 phrases, 89 restored and 0 removed; 63 had been deleted by
  118-R and 27 by 118-D (one by both). 82 restored phrases reach the three-office floor for D on some
  day, 81 for R. `df_weight` changes on 1,326 kept phrases. None of the 89 has a phrase page or a
  phrase-evidence entry. On 2026-06-30, the only published day in the window where one reaches the
  floor, none would enter the repeated-phrase table (its smallest row 9 offices, the largest
  restored phrase 5). Two of them ("the house of representatives", "look forward to working") are
  Daily Line talking-point labels on 2026-07-20, 07-21, 11-04 and 11-10; those come from claim
  clustering, which never read the cap, and do not change. Days after 2026-07-09 cannot be replayed
  on this machine. The corrections entry is drafted, not appended:
  `X:\onscript-data\drafts\staged\S74-11\corr-draft-df-min-docs.json`. **Reported, not decided:** the
  67 records dated 2025-01-01 and 01-02 (118th Congress, before `STAGE1_EPOCH`) are kept by
  normalize. After this fix they delete nothing, but they still set the ledger's `corpus_start` and
  can be a phrase's first carrier, which public surfaces already leave unattributed under the epoch
  rule. Suite 1,279.
- **P4 (F4), holidays, `65727b5f`.** The current gate, replayed on the committed daily counts (D+R+I
  statements per day from `discipline.json`, frozen in the test) with the audit's model (two
  assemble runs a day, every day landed at first look), force-finalizes exactly the eight days the
  audit named: 2025-12-24, 12-25, 12-26, 12-29, 12-30, 12-31, 2026-01-01 and 01-02; at Thanksgiving
  2025 it forces 11-26, 11-27 and 11-28. The calendar is committed in config (Thanksgiving Thursday
  through Sunday; Dec 24 through Jan 2). `readiness.expected_volume`, the S70 owner, names the
  holiday regime, and `day_readiness` treats a holiday day that is CLOSED as ready, recording
  `readiness.regime: "holiday"`, the count and `closed`. CLOSED is read from `collect-latest.json`:
  its `generated_at` and its `source_freshness.pushed_at` must both fall after the day ends in New
  York; missing evidence closes nothing and leaves today's gate. After: zero forced days over
  2025-12-15 to 2026-01-10, each holiday day published on the first run after it, and 2026-01-03 no
  longer two days late. Thanksgiving: Thursday to Sunday are not forced. The Wednesday before
  (2025-11-26, 61 statements against a 164 same-weekday baseline, 37 percent) is outside the window
  as ordered and is still forced, which delays Thursday and Friday by a day. A non-holiday collapse
  still holds and forces on the third calendar day, and a holiday day with no upstream push after it
  is held and forced as today. The forced reason and manifest alert now state the count, the
  baseline and share, and the days held. R-36.5 is unchanged: the assemble-side conditions are
  computed as before, a closed holiday day is not force-finalized, so R-36.5 does not hold it and it
  posts when it has claims. The collect volume alert withholds the ratio on holiday days and still
  pages a day holding nothing. Judged safe for release before Thu 2026-11-26 by its own tests.
  Suite 1,291.
- **P5 (F7), names, `c4907d16`.** `roster.refresh`, called by every collect in place of
  `roster.load()`, merges the members the cache has not seen, from the records just loaded and from
  the committed date-effective roster (offices serving after the epoch only). It never drops an
  entry, never blanks a present field, and sets chamber from the term data. On the local cache
  (888 entries, 2026-11-11), over the offices seated on 2026-07-26 (537) and 2026-11-20 (535): missing
  names 3 to 0 (A000383 Alan Armstrong, G000607 James Gallagher, G000608 Darline Graham); wrong
  chamber 77 to 0, 76 of them senators marked "house". A seated member present in the refreshed
  roster is classified `public_official`, not quarantined, and every author in the last seven
  committed day records (130 bioguides) resolves to a name through `site.member_name`. Suite 1,297.

Published numbers that would change on release:

| Surface | Before | After | Why |
|---|---|---|---|
| Date-effective caucus (symmetry, receipts strip, party columns, peak-day evidence, share cards, methodology table, awards), new days | D 257, R 269 | D 260, R 272 | F5: the six seated delegates join the population the numerators count |
| The same, from 2027-01-03 | D 32, R 31 ("40 of 32 (125.0%)") | no denominator, bare counts | F1: past the roster horizon the count is refused |
| `observed_publishing_offices` | every observed D or R office | offices the roster seats that day | F5: 4 of 1,095 party-days differ in the measured window |
| Surface class from 2027-01-03 | 7,212 of 9,418 tagged phrases read as message | 0 | F2: the 119 table judges the 120th, stamped |
| Phrase ledger | 284,212 phrases (raw mirror through 2026-07-09) | 284,301; 1,326 `df_weight` values move | F3 |
| Instrument fingerprint method versions | no `phrase_ledger`; denominators v1 | `phrase-ledger-v2`; `date-effective-denominators-v2` | P1, P3 |
| Holiday days (Thanksgiving Thu to Sun, Dec 24 to Jan 2) | held, force-finalized degraded, alerted | published on schedule, not degraded, posted when they have claims | F4 |
| Member names and chamber | 3 seated members unnamed, 77 wrong chambers | 0 and 0 | F7 |

Left for the issuing session: the roster refresh (a release decision, and the 120th needs one after
upstream lists it); the `party_affiliations` defect; whether the Thanksgiving window should include
the Wednesday before (2026-11-25 is next week); the P3 corrections entry; whether the pre-epoch
records stay in the corpus.

### Session 74-12 (2026-11-21, Fable): review and release of the S74-11 stack

The builder's six commits (`0e9797f3` to `0025016b`) were read in full and released with one
change and two ledger entries. Rulings:

- **R-74.12, the Thanksgiving window opens on Wednesday.** `HOLIDAY_THANKSGIVING_LEAD_DAYS = 1`.
  On the 2025 replay the Wednesday (61 statements, 37 percent of a 164 baseline) was forced and
  its hold published Thursday and Friday a day late; with it inside the window nothing in the
  week is forced. Closure evidence is still required, so a silent upstream holds as before.
  One year of evidence, a calendar and not a threshold; revisit after 2026-11-30 with this
  year's counts.
- **R-74.13, delegates join the denominator.** One population on both sides of the fraction
  (D 260, R 272 from the next assembled day). Removing them from numerators would have moved
  phrase counts and the three-office floor. Logged as
  `corr-2026-11-21-delegates-counted-above-not-below`.
- **R-74.14, the minimum stratum size is released** with
  `corr-2026-11-21-df-minimum-stratum-unread` (the builder's draft, dated). The measurement
  covers the raw mirror through 2026-07-09 only; the live ledger reported 166 phrases dropped
  as boilerplate on 2026-11-21 (`collect-latest.json`), and the first collect after release is
  the production measurement of how many return.
- **R-74.15, the roster refresh is its own release, not this one.** The July snapshot is two
  Democratic and up to two Republican seats stale on 80 published days. The refresh goes out
  the week of 2026-11-30 at a pinned revision, with `--split-party-affiliations` (a party
  switch is effective on its date; K000401 is the one office affected), and with a ledger entry
  naming the stale days. The 120th needs a second refresh once upstream lists it, about
  2027-01-05; until then days from 2027-01-03 print bare counts.
- **R-74.16, the 67 records dated 2025-01-01 and 01-02 stay.** Raw is append-only and the
  ledger no longer lets them vote. Public surfaces already leave pre-epoch carriers
  unattributed.

Corrections ledger: 9 to 11 entries. Not done here: verdicts-120 (needs 120th bill files), F6
(the legacy corpus-proxy caucus key), F8 (feed attestation for freshmen), F9 (task #403).

### Session 74-13 (2026-11-22, Opus): builder for work order S74-13, the roster refresh release

Work order S74-13, implementing R-74.15. Everything below is **committed locally on
`s74-343-hardening` and unpushed**; the issuing session reviews and pushes it the week of
2026-11-30.

- **P1, the refresh, `bd7b7e15`.** The roster is rebuilt by the committed builder at pinned
  revision `a263880e99a78b8cfaf0a2487e05558be389de3d`, still upstream's head on 2026-11-22
  (committed 2026-11-15, "Sen. Moody / Sen. Husted updates"), with `--split-party-affiliations`.
  Source sha256: `legislators-current.yaml` `e805231b...e5e753`, `legislators-historical.yaml`
  `ea7a1e35...e8a355`. 1,565 offices, 6,887 intervals. `valid_through` is 2027-01-02 by the code's
  own rule, so the horizon does not move. The unsplit path still reproduces the July file from
  `4458244` byte-for-byte against the committed blob (the working-tree copy differs only by the
  CRLF that `core.autocrlf` adds). **The split flag was wrong before it was used.** Upstream
  writes an affiliation's `end` in two conventions: equal to the next start (Jeffords, Specter,
  Manchin, Forbes, Martinez, Goode, Griffith, Alexander, Hall, Sablan) or as an inclusive last
  day, one day before the next start (Van Drew, Amash twice, Mitchell, Sinema, Kiley). The flag
  copied `end` into an exclusive bound, so K000401 sat in no party on 2026-03-08; S74-11's "429
  days" was measured with that gap. Segments now end where the next affiliation starts and the
  last ends with the term; any other shape stops the build. The flag changes 13 offices on some
  day from 2001 on: Alexander, Amash, Goode, Griffith, Hall, Jeffords, Kiley, Manchin, Mitchell,
  Specter, Sablan, Sinema and Van Drew (Forbes and Martinez split only before 2001). In the
  published era only Kiley moves: Republican through 2026-03-08, Independent from 2026-03-09, as
  upstream records. Upstream also changed, unrelated to the flag: Dixon (CA-32) and Vento (MN-4)
  no longer have a term ending in 2001 or later and leave the file; start dates moved for Baca
  (1999-11-06 to 11-18), Isakson (1999-01-06 to 02-25) and Wilson (2001-12-18 to 12-19); Gallagher
  gained an official URL. None of these touches a day from 2025-01-03.
- **The diff,** eligible offices per day and party (voting and nonvoting, the F5 population),
  July snapshot to refreshed:

  | Days | D | R | Offices, as upstream's term data states |
  |---|---|---|---|
  | 2025-01-03 to 2026-03-08 (430) | 0 | +1 (273 to 274 on 01-03) | K000401 Kiley: `party_affiliations` Republican to 2026-03-08 |
  | 2026-03-09 to 08-31 (176) | 0 | 0 | |
  | 2026-09-01 | +1 (260 to 261) | 0 | B001328 Blair, GA-13, term from 2026-09-01, `how: special-election` |
  | 2026-09-02 to 11-02 (62) | +2 (260 to 262) | 0 | and W000832 Wahab, CA-14, term from 2026-09-02 (no `how`) |
  | 2026-11-03 | +2 | +1 (272 to 273) | H001104 Husted, OH, appointed term's end moved from 2026-11-03 to 2026-12-15, `end-type: special-election` |
  | 2026-11-04 to 12-14 (41) | +2 | +2 (272 to 274) | and M001244 Moody, FL, new term 2026-11-04 to 2029-01-03, `how: special-election` |
  | 2026-12-15 to 2027-01-02 (19) | +2 | +1 (272 to 273) | Husted's term ends; upstream lists no Ohio successor |

  The predecessors (S001157 Scott, GA-13, to 2026-04-21; S001193 Swalwell, CA-14, to 2026-04-14)
  end identically in both files. Moody is unseated on 2026-11-03 in both, because upstream ends
  the appointed term on 2026-11-03 and starts the new one on 2026-11-04. Invariants on the new
  file, now tests: every day from 2025-01-03 to 2027-01-02 seats 430 to 434 voting House offices
  and 98 to 100 senators (the tests allow 425 to 435 and 96 to 100); no office has overlapping
  intervals and no interval starts on or after its end, in any year; `valid_through` equals the
  derived horizon. One test pinned an old value, `test_s74_11_denominators`'s inside-horizon
  control ("of 272 / of 260"); it now reads the counts from the committed roster.
- **P2, the stale window: drafted, not appended,** at
  `X:\onscript-data\drafts\staged\S74-13\corr-draft-roster-stale.json`, with the measurement
  scripts beside it. Committed audits exist for 133 days, 2026-06-30 to 2026-11-19, and every one
  is `date-effective-denominators-v1` (voting members only); 2026-11-20 has a collect-written
  record and no audit yet. Every published denominator equals the July snapshot's voting count
  for its day, so the comparison is voting to voting; the five offices involved are all voting
  members. Of the 116 audits from 2026-07-27, 80 (2026-09-01 to 11-19) carry a denominator the
  refresh changes: D 257 to 258 on 09-01 and 257 to 259 from 09-02; R 269 to 270 on 11-03 and 269
  to 271 from 11-04. 55 of those day pages print a share or total over it; the other 25 (weekends,
  10-26 and 11-03) print none, and only the 55 are `affected_days`. Rendering each committed
  record against its committed audit gives 983 printed shares (65 receipts strip, 918 party
  column). The largest effect is 0.084 percentage points (D, 28 of 257 printed 10.9 percent, 10.8
  percent of 259, 2026-09-11); 198 change in their printed decimal, none by more than 0.1. 516 of
  1,865 phrase-evidence records have a peak day in the window and print a changed total without a
  percentage. Days assembled from 2026-11-20 until the release carry v2 on the July snapshot
  (D 260, R 272) and are stale by 2 and 2; they do not exist yet, and the draft says to measure
  them before appending. Published records are not rewritten.
- **P3, the next refresh, `813ecfdd`.** docs/07 gains playbook P13 (the command, the invariants,
  the diff, when an entry is needed, the January step). `scripts/diff_date_effective_roster.py`
  prints the per-party runs with named offices and every office whose intervals moved. The
  watchdog, which already pages through ntfy twice a day, gains `check_roster_horizon`: every
  tick reports the committed horizon and the days left from the product day, and it alarms at 14
  days or fewer and past the horizon. On this snapshot it reads "speaks through 2027-01-02, 42d
  ahead" for product day 2026-11-21 and alarms from product day 2026-12-19.
- **Suite:** 1,297 at handoff; 1,303 after P1; 1,308 after P3.

Published numbers that would change on release:

| Surface | Before | After | Why |
|---|---|---|---|
| Date-effective party total on new days (symmetry audit, receipts strip, party columns, peak-day evidence, share cards, methodology table, `awards.json`), 2026-11-04 to 12-14 | D 260, R 272 (v2 on the July snapshot; the last published audit, 11-19 v1, reads D 257, R 269) | D 262, R 274 | Blair and Wahab seated; Husted's term extended; Moody re-seated |
| The same, 2026-12-15 to 2027-01-02 | D 260, R 272 | D 262, R 273 | Husted's term ends 2026-12-15 per upstream, no successor listed |
| The same, from 2027-01-03 | bare counts | bare counts | horizon unchanged until upstream lists the 120th |
| `observed_publishing_offices` | Blair or Wahab, if they publish, counted outside the roster | counted inside | seated in the refreshed roster |
| 55 published day pages, 2026-09-01 to 11-19 | no notice | linked to the roster correction once it is appended | P2; their numbers are not rewritten |
| Corrections ledger | 11 entries | 12, when the draft is appended | P2 |
| Watchdog | no roster finding | `roster_horizon` on every tick; alarms from product day 2026-12-19 | P3 |

Left for the issuing session: append the P2 entry after measuring the v2 days assembled before
the release; whether the watchdog should page twice a day from 2026-12-19 until upstream lists
the 120th (about 34 pages if upstream lists it near 2027-01-05) or at a lower priority; the Ohio
Senate seat from 2026-12-15 is vacant in upstream's data, so the Republican total drops by one
until upstream records a successor.

### Session 74-14 (2026-11-21, Fable): roster refresh released; no flip on Nov 30

The S74-13 commits (`bd7b7e15`, `813ecfdd`, `39a07c0b`) were read and released the same evening,
before the first assemble on the S74-11 stack. The flip packet commissioned by R-74.9 came back
(X:/onscript-data/drafts/staged/FLIP-PACKET-2026-11-30/PACKET.md). Rulings:

- **R-74.17, the roster-horizon warning pages on set days.** Inside the 14-day window the
  watchdog carries the finding on every tick and pages only at 14, 7, 3, 1 and 0 days left
  (`ROSTER_HORIZON_PAGE_DAYS`); past the horizon every tick pages. As built it would have paged
  twice a day for seventeen days with nothing to act on until upstream lists the 120th, which
  is how the October outage's alerts stopped being read.
- **R-74.18, the roster refresh is released now, amending the timing in R-74.15.** No day had
  yet been assembled on the S74-11 stack, so releasing first means the published total moves
  once (D 257 to 262, R 269 to 274) and never prints the intermediate 260 and 272, and no day
  is added to the stale window. Logged as `corr-2026-11-21-roster-snapshot-stale`: 55 day
  pages, largest effect on a printed share 0.08 percentage points. Upstream ends one Ohio
  Senate term on 2026-12-15 and lists no successor, so R is 273 from that day until upstream
  changes; that is upstream's record and is not adjusted here.
- **R-74.19, duet quotes pass the person-span screen.** A quote containing a quarantined
  (non-official) person span is not shown; a duet with an empty side does not render. Applied
  at render time; stored records are not rewritten. Build work is in work order S74-15.
- **R-74.20, no flip on Mon Nov 30; concordance is not first (amends R-74.9).** The packet
  opened the artifacts: the concordance page would print a window that starts before the epoch
  and ends on an unfinished day, names one member on two receipts, and rests on generic
  phrases; no dark surface renders clean; the digest clause of the gate has been green on 1 of
  16 Mondays. Provisional order, each flip Michael's and each under the gate: duet Dec 7,
  nomenclature_tags Dec 14, none Dec 21 to Jan 4, authors_vessels Jan 11, concordance Jan 18.
  The order is confirmed or amended when S74-15 and the verifier-drop diagnosis report.
- **R-74.21, the bill and committee name index gets its own measured release.** The committed
  tables are a 2026-07-16 snapshot; tag rates fell to about zero from August, so titles
  introduced since then pass the name gate as messages. S74-15 Package 1 rebuilds, measures
  the effect on published selections, and drafts the ledger entry.

Corrections ledger: 11 to 12 entries.

### Session 74-15 (2026-11-23, Opus): builder for work order S74-15

Work order S74-15 (`X:\onscript-data\drafts\staged\WORK-ORDER-S74-15.md`), implementing the flip
packet's sections 2.1, 2.6, 2.7 and 5 and the verifier-drop diagnosis. P1c/d was reviewed and pushed
(`956ab44a`, main `1c5694c4`); everything after it is **committed locally on `s74-343-hardening` and
unpushed**. Scripts and outputs are in `X:\onscript-data\drafts\staged\S74-15\`. Day records,
manifests and the concordance artifact were read at the pinned commit `1c5694c4` (new helper
`tests/_pinned.py`, docs/37 rule 3).

- **P1, the name index. a/b stopped; c/d `956ab44a`.** The verdicts table is a ratio over the whole
  congress-119 corpus. The local `data/state/statements.jsonl.gz` is the July corpus the 2026-07-16
  table was built on (75,989 rows, 2025-01-01 to 2026-07-09, 75,757 eligible); production holds
  91,500 kept statements (`collect-latest.json`). The `data-latest` download was not authorised
  (task #409), so no table was rebuilt, no selection measured and no corrections entry drafted. The
  command and the mirror-resume trap (the bill fetch reuses the July zips unless
  `ONSCRIPT_DEEP_ROOT` points at an empty root) are in docs/07 P14. Built: `nomenclature.index_age`;
  `nomenclature_index_version` and `nomenclature_index_age_days` beside `nomenclature_rate` in both
  party rows of the symmetry audit; `watchdog.check_nomenclature_index`, paging when the age first
  exceeds `config.NOMENCLATURE_INDEX_MAX_AGE_DAYS` (21, an operations constant outside the
  fingerprint) and every 7 days after. On the July index (age 128 on 2026-11-21) it pages on product
  days 2026-11-27, 12-04 and weekly.
- **P4b, fallback reasons, `21ee9ca5`.** distill records an additive `rejection` field (categories
  only: banned-style, counted-phrase, sentence-mapping, unbound-quote, uncounted-number, claim-ids,
  ungrounded-quote, voice-error); `verify.daily_line_reason_categories` owns the mapping. Every public
  explanation of a fallback or withheld line is `site.composite_reasons`, from the recorded state;
  a past day with no category reads "composed deterministically after the model text failed a
  publication check". `corrected_line` carries the cause of a withholding. Measured over 135 pinned
  day pages: 121 gain a recorded-reason clause; four party-days that read "withheld under the privacy
  floor" had no privacy cause (2026-07-11, 07-15, 07-16 R: connective scaffolding; 09-16 R: quote
  binding) and now state theirs; 09-16 R's panel state reads `withheld_verifier_failure`, not
  `corrected`. The recomposed-for-privacy clause says "the stored version", not "the model's
  version". **P4d:** 09-16 R is the curly apostrophe. `quotes_bound_to_talking_points` folds the
  quote's typography (U+2019 to ') and then asks `contains_gram` whether the folded quote carries the
  unfolded label; "president's" and "president\u2019s" (U+2019) differ, so the deterministic composite failed
  binding to its own label. Reproduced as an expected-fail test; no verifier check was changed.
  HOMEPAGE_HONESTY_NOTE, before: "when a day's verified claims cannot support a model-written
  composite, that party's line is composed deterministically...". After: "a party's line is composed
  deterministically from the day's measured statistics whenever the model voice is not called or its
  text fails a publication check... Each line states its own generator and reason, so the two parties
  can differ on the same day." For approval.
- **P2, the digest, `467b1fa2`.** `site.reading_state` is the one resolution of the R-36.4 state
  from a reading's manifest; the homepage renders through it and the brief's streak arm reads it, so
  a pending product day (lag 1) is green on both. The arm prints two labelled counts: consecutive
  days with a published record, and `ops.unattended_streak` (now `limit=None`-walkable; the gate's
  cap is unchanged). On the pinned manifests the second starts 2026-11-11 and breaks at the
  dispatched backfill; the first spans the outage. The ops.py comment now says `degraded` covers
  forced finalize and the withheld stub, not `deterministic_fallback`. Docs: docs/27 states the
  observed delay after the cron slot, 2026-11-12 to 11-21 (20 collect, 20 assemble runs,
  `gh-run-list.tsv`, `p2_cron_delay.py`): collect 0.2 to 9.2 hours (median 6.2), assemble 3.7 to 9.7
  (median 6.1). docs/23's "precisely two lines" is scoped to the launch flip. docs/07 section 2
  matches the code (gate clause, same-weekday baseline, claims offered). docs/37 rule 14 still says
  crons drift up to 90 minutes; it is binding and was not edited here.
- **P3, the Duet, `843ed868`.** Labels go through `member_name`; no raw bioguide renders on
  2026-09-24 or 09-30. R-74.19 at render time with `privacy.person_spans` (private or quarantine):
  over the 498 pinned quotes it withholds **261 (D 123, R 138)**; **27 of 83 duets** lose a side and
  stop rendering, on 18 days; 25 of 33 duet days still show a panel. Almost every held span is a
  capitalized bill, place or title run ("National Defense Authorization Act" 10, "U.S" 9, "H.R" 7,
  "President Trump" 6), not a private person: the quarantine class is what the ledger already
  excludes, applied to whole sentences. Author resolution uses the local roster cache. The
  other-speaker rule, one sentence: a quote is withheld when the nearest capitalized run before a
  speech verb (said, says, saying, stated, added, noted), ignoring pronouns, articles and titles,
  lacks the member's surname. It withholds 1 of 498 (the 11-19 Grassley release quoting Joe Murphy
  of the Iowa Business Council), which the person-span screen also withholds; read correct. 40 kept
  quotes read, none another speaker's. Of the packet's 16 "not the member's own sentence", 15 are
  the member's own words in office attribution ("Courtney said", "Senator Britt said") or quoted
  terms. The ships-OFF literal in test_duet.py is gone; duet is not in `DELIBERATELY_RELEASED`.
- **P4, the Concordance, `cb234e67`.** The window is `STAGE1_EPOCH` to the last final day, enforced
  on the statements that enter the index. Receipts are distinct phrases only; a member with fewer
  than `CONCORDANCE_RECEIPTS_MAX` distinct receipts is omitted and counted
  (`excluded_below_receipts`), the option consistent with config.py's written naming gate; this
  also omits any index-0 member. Measured on the pinned artifact (generated 2026-11-23T00:23Z,
  window 2025-01-01 to 2026-11-21, 535 named): D n 262, mean 0.656, median 0.658, share above 0.5
  0.943; R n 273, mean 0.611, median 0.612, share 0.824; gap +0.045 mean, +0.047 median. 15 named
  rows carry only 2 distinct receipt phrases; 26 rows carry 31 pre-epoch receipts; 0 rows are
  index 0. **Not measured:** the 45- and 90-day windows and the volume-equalised subsampling need
  the statements corpus and ledger through November; the local corpus ends 2026-07-09. The window
  length and `CONCORDANCE_PEAK_FLOOR` are unchanged.
- **P4c, the clusterer replay: stopped, as ordered** (needs the same corpus as P1).
- **Suite:** 1,313 at the P1c/d handoff; 1,321 after P4b; 1,324 after P2; 1,328 after P3; 1,330
  after P4.

Published or repository-public numbers that would change on release:

| Surface | Before | After | Why |
|---|---|---|---|
| Honesty banner, homepage and 121 of 135 day pages | one asserted cause | the recorded reason per party | P4b |
| Day pages 2026-07-11, 07-15, 07-16, 09-16 (R) | "withheld under the privacy floor" | the scaffolding or quote-binding reason | P4b |
| 2026-09-16 R panel state | `corrected` | `withheld_verifier_failure` | P4b |
| New day records | no rejection reason | additive `rejection` categories | P4b |
| `data/derived/brief/<day>.json` streak arm | RED on a pending day; one count (128 over the outage) | gate colour; two labelled counts | P2 |
| `concordance.json` (dark, public in the repo) | window 2025-01-01 to an unfinished day; 15 rows on 2 distinct phrases; 31 pre-epoch receipts | window from 2025-01-03 to the last final day; distinct receipts or the row omitted; every index recomputed on the new window; `excluded_below_receipts`, `window_rule` | P4 |
| Duet panel (dark) | raw bioguides on 4 quotes; all 498 quotes shown | names; 261 quotes and 27 duets withheld | P3 |
| docs/27, docs/23, docs/07 | stated cron drift and health definitions | observed values | P2 |

Left for the issuing session: the honesty-note wording; whether the person-span screen should
exempt names the bill-and-committee index or the roster resolves, since as built it withholds half
the Duet's quotes for bill titles and place names; that the naming gate omits index-0 members, which
raises the published distribution; P1a/b, P4c and the P4 window measurements once the production
corpus is authorised (#409); the curly-apostrophe fix (a verifier change, not made here).

### Session 74-16 (2026-11-23, Fable): review and release of S74-15

Weekend check: every scheduled run from 11-21 to 11-23 succeeded, none forced or degraded; the
11-20 and 11-21 audits carry D 262 and R 274. The first collect on the S74-11 stack reported 73
phrases dropped as boilerplate against 166 the run before, so 93 returned to the ledger
(`collect-latest.json`, `phrase_engine.df_boilerplate`). The verifier-drop diagnosis is saved at
X:/onscript-data/drafts/staged/VERIFIER-DROP/. Rulings:

- **R-74.22, the homepage honesty note is approved as the builder reworded it.** It no longer
  asserts one cause for every deterministic line.
- **R-74.23, S74-15 is released whole.** Packages 4b and 2 change live pages and the owner's
  digest. Packages 3 and 4 stay behind their flags; `concordance.json` changes in the repository.
- **R-74.24, open before any duet flip.** The person-span screen of R-74.19 withholds 261 of 498
  stored quotes because it holds bill titles, places and offices as if they were private people.
  The ruling stands as the safe default; a measured exemption for spans the roster or the name
  index resolves is a later order, and duet does not flip on a half-empty panel.
- **R-74.25, open before any concordance flip.** Omitting members without three distinct receipts
  removes every index-0 member and lifts the published mean. The distribution must be computed
  over all members and only the naming gated. Window length and the floor remain unruled until
  the 45- and 90-day measurements run on the production corpus (#409).
- **R-74.26, the curly-apostrophe mismatch in `verify_daily_line` is a defect to fix.** It
  withheld R on 2026-09-16 against its own label. The fix ships with a method-version bump and
  a ledger entry, in the next order.
- **On #279 (Michael's):** the recommendation is to leave the 25 percent line alone until the
  clusterer stops offering groups no phrase of which has three carriers, then re-measure.

### Session 74-17 (2026-11-24, Opus): builder for work order S74-17

Work order S74-17 (`X:\onscript-data\drafts\staged\WORK-ORDER-S74-17.md`) with the priority insert
P0. Everything below is **committed locally on `s74-343-hardening` and unpushed**. Inputs: the
`data-latest` assets of 2026-11-23 (task #409), read in place at
`X:\onscript-data\replay\data-latest-2026-11-23\`; day records, manifests and audits read at main
`2426aedc`. Scripts and outputs: `X:\onscript-data\drafts\staged\S74-17\`. **Redaction:** the
public assets replace each admitted private form with a `<private-individual-…>` label and change
nothing else; 116 of 91,200 congress-119 statements (0.13 percent) carry one, the same text
production's own ledger reads, so no ratio below moves by more than those documents.

- **P0, `7abbef24`.** The status page read "Overall status: red" on a healthy day because RUN A put
  three informational lines (cursor held, backfill, volume comparison withheld) in the `alerts`
  list the incident check reads. Collect now writes them to an additive `notes` list composed by
  `pipeline/collect_notes.py`; the incident reads fault alerts only, and manifests written before
  the split are classified by the writer's own prefixes. Replay over the 120 committed collect
  manifests: 81 carried alerts, 57 notes alone, **51 read red for notes alone** with a clean
  assemble and post (2026-08-13 to 2026-11-23). Reported, not changed: `_worst` ranks unknown below
  green, so the overall reads green while verifier-drop is unknown, which the page's own sentence
  ("an unavailable value is unknown, never green") contradicts.
- **A, `ea2324f1`.** The name index is rebuilt (bills 20,197, names 15,502 from 13,570; committee
  names 1,097, one renamed) and measured on the production corpus. **The builder had to change:**
  its verdict domain went through the person-span gate, which since W4 (2026-07-25) drops every
  n-gram touching a capitalized run, which is how bill titles are written; a first build kept 726
  tagged phrases of the July table's 9,418 and dropped titles the clusterer still offers as talking
  points. The domain is now counted without the gate (offline builder only; the ledger is
  unchanged): 446,843 sync phrases, 9,646 tagged; 1,577 newly tagged, 1,349 no longer (1,283 no
  longer measured in the domain on the production corpus, 66 below the 0.80 ratio); no published
  item loses the class. **Effect on what was published, 2026-07-27 to 11-22:** 8 Daily Line
  talking points (D 4, R 4) and 4 posted lines (D 1, R 3) on 5 days (08-07, 09-16, 11-09, 11-19,
  11-20) carried a phrase the refreshed table classes as an official name: fragments of the
  Lindsey O. Graham Sanctioning Russia and Iran Act and of the Bipartisan American Affordability Act.
  Both bills were in the July snapshot; the phrases were coined after its statements ended. Also 3
  party-column rows (D 2, R 1) and 1 dark Unison pick, from the WRDA of 2026 (S. 601), titled after
  July. Rendered pages are unchanged. **Correction to R-74.21's premise:** the tag-rate collapse
  from August is the W4 person-span gate removing capitalized titles from the ledger, not the stale
  index; the refresh moves selections on 5 days. Ledger entry drafted
  (`S74-17\corr-draft-name-index-stale.json`). On release the fingerprint's `nomenclature_index`
  and the audit's `nomenclature_index_version` move to 2026-11-23 and the code-tree hash moves;
  `thresholds_sha` does not (the tagger flag is dark). P14 corrected: the mirror lands in the
  parent of `ONSCRIPT_DEEP_ROOT`.
- **C, `87d3f2a5`.** Both sides of quote binding and of the sentence-to-claim mapping are folded;
  every other comparison in verify.py and the receipt path already folded both sides or compares a
  label with the text it was coined from. `structured-composite-v2`. Of the 5 stored withheld lines
  only **2026-09-16 R** was this defect; the logged Sonnet rejection that day also failed the
  counted-phrase check, so no model-written line was lost to it in the surviving logs. The 09-16 R
  page now shows its re-composed line with a note that it was withheld when published. Ledger
  entry drafted (`S74-17\corr-draft-curly-apostrophe-binding.json`).
- **B, measured only (`S74-17\b_candidate.patch`, `b_replay.py`, `b_summary.py`).** The replay
  covers 119 published days (238 party-days) from 2026-07-27 using production's own extraction
  cache; 174 party-days on 69 days reproduce the committed kept claims and `rejected_keys`
  exactly; every one that does not has a different statement population today than at
  publication (late statements), none differs otherwise. The candidate (offer only when the naming
  phrase has 3 carriers) is an offer filter, because the clusterer already names by the
  most-carried phrase: offered 318 to 218, kept 169 to 169, dropped 149 to 49 (46.9 to 22.5
  percent; D 50.5 to 24.3, R 38.8 to 18.9); FAMILY_QUORUM drops 100 to 0; receipt-binding 48 and
  claim-contract 1 stay. **Claims newly kept: 0. Claims lost: 0.** No party-day changes state. On
  the 174 reproducing party-days: 39.8 to 13.9 percent. The 7-day digest arm over the 17 Monday
  briefs: 2 green under the current rule, 11 green under the candidate. "Energy and
  infrastructure projects" (R 11-19) stays lost: it failed receipt binding, not quorum.
- **E, `c06d97cd` and measurements.** `concordance.json` gains `distribution` over every member
  with solo statements in the window; naming stays gated. Window table, production corpus, ledger
  peaks as `build_concordance` reads them (index by party, mean / median / share above 0.5):

  | Window | D | R | Gap (mean) | Equalised volume, 20 draws, peaks re-measured: gap |
  |---|---|---|---|---|
  | (i) 2025-01-03 to 2026-11-22 | 0.657 / 0.660 / 0.943 | 0.610 / 0.613 / 0.819 | +0.047 | -0.012 (-0.029 to +0.001) |
  | (ii) 45 days from 2026-10-09 | 0.624 / 0.625 / 0.636 | 0.546 / 0.500 / 0.495 | +0.079 | 0.000 |
  | (iii) 90 days from 2026-08-25 | 0.616 / 0.617 / 0.709 | 0.568 / 0.583 / 0.584 | +0.048 | -0.003 |

  Two findings for the ruling. On equal volume the D-R gap disappears in every window. And the 15
  office floor only works with peaks taken over the whole ledger: measured inside a 45-day window
  no phrase reaches it (every index 0) and inside 90 days the mean is 0.05. These runs read the
  first, gated verdicts table (a `kept` set of 627 phrases, all ledger phrases that already exclude
  capitalized titles), so the name exclusion is slightly weaker than the committed table's.
- **D, `c23d58f9`.** The duet screen exempts a quarantined span only when the roster or the
  refreshed name index resolves it. 480 held spans in 261 quotes: member 66, name index 63, place
  48, office 130, organisation 22, other 151 (`S74-17\d_spans.json`). Every "other" span and 60 of
  the rest were read; 9 are private individuals (a journalist held abroad, a former hostage and the
  street named for him, veterans and constituents honoured, a business-council official), all in
  "other", none released. Quotes shown D 126 to 143, R 111 to 130; withheld D 123 to 106, R 138 to
  119; duets rendering 56 to 65 of 83. Exempting places, offices and organisations too would leave
  110 withheld. Phrase-evidence rendering does not use this screen.
- **Suite:** 1,330 at handoff; 1,335 after P0, C and E; 1,338 after A and D; 1,340 with this entry.

Published or repository-public numbers that would change on release:

| Surface | Before | After | Why |
|---|---|---|---|
| Status page overall | red on notes alone (51 of 120 collect runs) | the faults' status | P0 |
| Collect manifests | `alerts` only | `alerts` plus `notes` | P0 |
| Daily Line selection (new days) | July name index | refreshed index; titles coined since July segregate | A |
| Symmetry audit | `nomenclature_index_version` 2026-07-16, age 130+ | 2026-11-23 | A |
| Instrument fingerprint | July index, structured-composite-v1 | 2026-11-23, v2 | A, C |
| Day page 2026-09-16 (R) | withheld | the re-composed line, noted as withheld when published | C |
| Corrections ledger | 12 entries | 14 when the two drafts are appended | A, C |
| `concordance.json` (dark) | no distribution | `distribution` over all members | E |
| Duet (dark) | 56 of 83 duets render | 65 of 83 | D |

Left for the issuing session: the two ledger entries; the candidate clusterer rule (#279), which
removes only quorum-short offers; the Concordance window and floor; whether the duet exemption
should extend to places and offices; whether overall status should read unknown when a check is
unknown.

### Session 74-18 (2026-11-24, Fable): review and release of S74-17

P7 published 2026-11-23 about 22:54Z. The production corpus was downloaded with Michael's
approval (task #409, closed) to X:/onscript-data/replay/data-latest-2026-11-23/. Michael asked
why the status page read red; Package 0 (`7abbef24`) was released alone on 2026-11-23. Rulings:

- **R-74.27, S74-17 is released:** the refreshed name index, the quote-binding fix, and the
  dark duet and concordance changes. Ledger entries
  `corr-2026-11-23-name-index-snapshot-stale` (five days) and
  `corr-2026-11-23-curly-apostrophe-quote-binding` (2026-09-16 R) are appended; 12 to 14.
- **R-74.28, R-74.21's premise is corrected.** The fall in name-tag rates from August was not
  caused by the stale index. The person-span gate added 2026-07-25 keeps capitalized runs,
  which is how bill titles are written, out of the phrase ledger, so there was little left to
  tag. The stale index did misclass phrases on five published days, which is what the ledger
  entry states. The verdict builder now counts its domain without that gate, because the claim
  clusterer does not apply it; the daily ledger is unchanged.
- **R-74.29, the clusterer candidate is not adopted here.** Replayed on 69 days it changes no
  published claim and takes the drop rate from 46.9 to 22.5 percent, but it does so by never
  offering a below-quorum group, which also removes that group's logged rejection
  (`tests/test_claim_binding.py` holds the log as intended behaviour). The alternative keeps
  the log and counts quorum-short candidates separately from offered claims. Which of the two
  the gate should measure is the substance of task #279 and goes to Michael with the evidence
  (X:/onscript-data/drafts/staged/S74-17/b_*).
- **R-74.30, the overall status line states how many checks are unknown.** The ladder ranks
  unknown below green, so the line could read green beside an unmeasured check.
- **R-74.31, the duet exemption stays narrow** (roster or name index only; places and offices
  are not exempted). 65 of 83 duets render. Not ruled: the concordance window and floor; the
  floor is only meaningful with peaks taken over the whole corpus, and with statement volume
  equalised the D-R gap disappears in all three windows, so no cross-party reading of that
  page is supportable.

### Session 74-19 (2026-11-30, Fable): post wording

Michael read the Thanksgiving post ("1 publications were observed ... Composite state:
withheld_no_eligible_claim. We released 1 statements") and asked for it to be corrected.
`f371ccf3`: a count of one is singular in the measurement lead and the quiet-day line, and a
post states the composite's state in reader words from `public_strings.COMPOSITE_STATE_POST_TEXT`
(tested against the live `distill.COMPOSITE_STATES`). The day page keeps the identifier. Stored
day records and posts already made are not rewritten. `34268602`: two tests that read live
committed days assumed non-holiday volume (a paging day inside the Thanksgiving regime; a floor
of 50 authors in seven days where the week held 48); neither was a production fault and no
alert fired. Suite 1341 passed.

### Session 74-20 (2026-11-30, Fable): rulings under Michael's delegation

Michael delegated the open rulings ("make whatever decisions align with our goals and
expectations, are robust and ambitious, and have the proper motivations behind them"). Sends,
posts for backfilled days, and FEATURES flips stay his (R-74.10 stands).

- **R-74.32, the verifier-drop gate measures quorum-eligible claims (the substance of #279).**
  A candidate group with fewer than three distinct source units could never publish; its
  rejection describes how candidates are enumerated, not a verifier finding. Such groups stay
  in the rejection log (R-74.29) and are counted under their own label; the SLO (0.25, windows
  and minimum volume unchanged) runs on the rest. Both numbers are shown with their
  denominators and the date the definition changed. Motive, stated so it can be checked: the
  number must be what its name says. The S74-17 replay put the eligible rate at 22.5 percent,
  which is near the line; the builder reports the real windows and tunes nothing. Work order
  S74-20 Package A. Not yet built or released at this entry.
- **R-74.33, no prompt pin moves without a replay.** The model-written composite appeared on
  about a fifth of party-days that had claims. Work order S74-20 Package B first establishes
  the recorded cause of every fallback, then replays the fallen-back party-days under the live
  P2 v1.3 and the dark v1.4 with the same verifier, both parties, every eligible day. If the
  cause is the prompt and v1.4 is materially better, it is the Monday 2026-12-07 flip candidate
  and goes to Michael as a packet; if the cause is elsewhere, that is fixed instead.
- **R-74.34, a third scheduled pass (collect 03:30Z, assemble 05:30Z).** Estimator: hours from
  the nearest preceding cron time to the run's `createdAt`, scheduled events only, via
  `gh run list`. 119 RUN A runs since 2026-09-29: median 5.1, p90 8.1, max 10.0 hours; 106
  RUN B runs since 2026-10-07: median 4.8, p90 8.0, max 9.9. The watchdog (minute :00) shows
  the same delay as the pipelines (minute :30), so moving the minute is not expected to help.
  From 11-25 the 09:30Z pass arrived at 17:40 to 19:30Z. An event scheduled at 03:30Z and
  delayed as measured lands in the intended morning window; on a punctual scheduler it is a
  repeat pass that finalizes nothing new. collect.yml already said more passes were intended
  once the repo was public. Known cost: a third queued run in the concurrency group cancels a
  pending one, and the watchdog pages on a cancelled latest run; passes are kept six hours
  apart to make that rare. Review after 2026-12-14 with the same estimator: removed if the
  morning finalization has not moved earlier.
- **R-74.35, the flip calendar.** No flip 11-30 (R-74.20). 12-07: the voice prompt if
  Package B supports it, otherwise none. 12-14: `nomenclature_tags`. None 12-21 through 01-04
  (year-end regime, Congress turnover). 01-11: `authors_vessels`. The duet waits until it
  renders every pair it lists (65 of 83 today). The concordance page leaves the calendar: with
  volume equalised it supports no cross-party reading (R-74.31), and a page that invites one
  is not flipped until it is redesigned.

Release of Package A (same day). Estimator: claims dropped over claims offered, both parties,
from the committed assemble manifests and day records 2026-07-18 to 2026-11-28
(X:/onscript-data/drafts/staged/S74-20/a_series.py). Every candidate: 133 of 286, 46.5
percent, of which 91 quorum-short. Quorum-eligible: 42 of 195, 21.5 percent (D 25 of 118, R 17
of 77). Thirty-day window ending 11-28: 6 of 33 against 19 of 46. The new measure is not
uniformly green: 31 of 134 thirty-day windows are red, including every one ending 10-15 to
10-29. Three Democratic party-days before the rejection log (07-13, 07-16, 07-17) are counted
under the old definition and listed. Ledger entry
`corr-2026-11-30-verifier-drop-counted-quorum-short-candidates` appended, 14 to 15; the
methodology sentence "No method has changed since launch" was false and is replaced.

- **R-74.36, the Monday brief keeps no volume floor.** The status page reads a window under
  30 offered claims as unknown; nearly every seven-day window is under that floor, and in the
  brief unknown is never green, so a floor there would leave the gate permanently unreadable.
  Left as is and open: under the new measure the brief would have read red on 4 of 19 Mondays
  on counts of 5 to 33. What window the Monday gate should read is not ruled here.
- **R-74.37, the verifier is examined before any prompt comparison.** Package B: of 88
  party-days with an eligible claim since 07-13, 26 are model-written (D 13 of 52, R 13 of
  36); 15 of 19 in the first fortnight, 11 of 69 since. The model was called every time. Of 62
  fallbacks, 42 have a named check in the run logs (counted-phrase 37, banned style 13,
  sentence-mapping 12) and 20 are unrecoverable because rejected model text is not stored.
  The builder's demonstration: moving one period inside the closing quotation mark of each of
  66 passing deterministic lines makes all 66 fail. Whether that explains the real failures is
  unproven for the same reason. Ordered as work order S74-21: fix the two checks, store the
  rejected text and its failing checks going forward, then replay. The replay is blocked on
  task #431 (the CLI's sign-in expired), so there is no prompt flip packet for 12-07.

### Session 74-21 (2026-11-30, Fable): review and release of the verifier quote fix

- **R-74.38, S74-21 Packages 1 and 2 are released** (`20f59661`, `503c844d`). Every quote
  comparison goes through `verify.quote_text`, which removes at most one trailing period or
  comma inside the closing mark; a sentence may end after a closing quotation mark. Replay of
  `verify.verify_daily_line` over every committed day, both parties, stored and rebuilt
  deterministic lines (568 verdicts, X:/onscript-data/drafts/staged/S74-21/): 0 change, so no
  published line is affected and no ledger entry is owed. The 66-line demonstration: 66
  rejected before, 0 after. Method version `structured-composite-v3`. Whether this raises the
  share of model-written composites is not known until days are assembled under it; the claim
  is only that a correct line is no longer refused for its punctuation.
- **R-74.39, rejected model text is kept nowhere.** No location in CI is private end to end
  (public repository, public logs and release). The day record keeps the failing checks' names
  and the text's sha256. The run log printed raw verifier reasons, two kinds of which quote
  spans of unverified model text; it now prints check names and a hash prefix. Run logs
  already written still hold such spans; deleting them is Michael's decision (task filed).
- The prompt replay (v1.3 against v1.4) remains blocked on task #431.
- Observed at 22:00Z: no scheduled run of any workflow had been created since 03:52Z. The
  watchdog is itself scheduled by GitHub, so it cannot observe a scheduler that stops.

### Session 74-22 (2026-12-21, Fable): the data root leaves X:, the salt is CI-only

The operator's `X:` drive, which held `X:\onscript-data`, failed on 2026-11-30. Its contents
were not recovered beyond the `data-latest` release and Michael's recovered drafts.

- **The data root is one setting.** `pipeline/dataroot.py` defines `DATA_ROOT` from
  `ONSCRIPT_DATA_ROOT`, default `H:\onscript-data` (the pooled, parity-protected volume). The ten
  `scripts/search/` measurements that hardcoded `Path("X:/onscript-data/...")` now resolve
  through it with the same relative paths; `pipeline/deep/lanes.py` still follows the
  `data/state` junction and changed only its comment. Docstrings that named `X:` now name the
  setting. Dated entries in this file and the other historical documents are not rewritten:
  `X:\onscript-data\...` there means the same relative path under the new root (docs/07 note).
  `tests/test_data_root.py` forbids a `Path("X:` literal in tracked code under `pipeline/`,
  `scripts/` and `.github/`, and pins the variable and its default.
- **The privacy salt is held only as the `PRIVACY_SALT` Actions secret.** It is not rotated
  (rotation orphans every committed hash and the canary). `pipeline/privacy.py` loses the
  on-disk fallback (`DEFAULT_SALT_FILE`, `PRIVACY_SALT_FILE`); without the env var the gate
  refuses as before, and the message says privacy-gated steps run in CI.
  `scripts/privacy_add.py --check` runs gates (0), (a) and (b) without the salt on any machine;
  the "already present" check and the write resolve the salt lazily and run in the new
  `privacy-admit` workflow (`workflow_dispatch`, no inputs, forms from the one-time
  `PRIVACY_ADD_FORMS` secret via `--forms-env`, hashes-only artifact, no commit or push). In
  that mode no form is printed. The writer also refuses an empty roster and a salt that does
  not match the committed canary. The workflow is unproven until its first live dispatch
  (Art. XVI), and gate (c), the archive scan, is still the operator's job.
  `tests/test_privacy_ci_only.py` covers the ignored salt file, salt-free `--check`, and a
  `--forms-env` write whose output carries no form token.
- `scripts/measure_ledger_build.py` and `scripts/ops/history-rewrite/extract_names.py` need the
  salt and now fail closed locally; they are unchanged.

### Event alarm (2026-12-23): built, tested once, switched off

An alarm for days when many offices of both parties take up the same new words at once. Definition, outside register of past events and eight pass marks were committed before any result
(`evaluation/alarm/PREREGISTRATION.md`, then `PREREGISTRATION-2.md` after version 1 was rejected on tuning days). **It failed one of the eight:** 4 of 28 core events caught, against a mark of 67 percent. 27
alarms in 47.6 months, 4 judged false by AI readers. `docs/40-EVENT-ALARM.md` has the switches, both off, the order for turning them on, and the known faults. `evaluation/alarm/RESULTS.md` has every figure.

Three reviewers who did not build it found faults, since fixed: a notice could be lost when an earlier run already held the releases or when ntfy failed; a name could show through a link, a hashtag, an accent or a
lower-case twin; words that were not new were listed as new; an alarm cited no releases. The real privacy list, held only in Actions, has not been run against it.

### S5.1 Vote No, Take the Dough (2026-12-24, Opus): run, matcher failed, parked

Paired No votes on 50 laws (102 official roll calls) with the same member's later money releases. The reading check
found 23 of 26 Democratic and 33 of 50 Republican counted pairs wrong, against a line of 30 percent, so no party
rate is reported. 21 pairs survived hand reading (D 3, R 18). Result and limits: `docs/41-S5.1-VOTE-NO-PROTOCOL.md`; verdict: docs/13. Named pairs
are in `DATA_ROOT/evidence/S5.1`, not here. Open: 977 releases misfiled between two members named Collins
(`C001129`), the same fault as `K000393`; not fixed.
