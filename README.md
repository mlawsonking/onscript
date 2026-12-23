# OnScript

OnScript is a live, daily measurement of the exact language U.S. members of Congress publish.
Every complete day is compressed into one composite voice per party, mechanically verified against
member statements, and published with receipts. Two automated Bluesky accounts, one per party, post
the day's threads; the site's post archive lists what was posted. The same pipeline, prompts, and
thresholds run for both parties.

- Live instrument: [onscript.news](https://onscript.news)
- Methodology and nightly audit: [onscript.news/methodology.html](https://onscript.news/methodology.html)
- Rolling raw/state release: [data-latest](https://github.com/mlawsonking/onscript/releases/tag/data-latest)
- Governing invariants: [`docs/06-CONSTITUTION.md`](docs/06-CONSTITUTION.md)
- Build and operating record: [`docs/04-BUILDLOG.md`](docs/04-BUILDLOG.md) and
  [`docs/07-OPERATIONS.md`](docs/07-OPERATIONS.md)

## Production rhythm

GitHub Actions is the runtime. Two scheduled passes let a late upstream day recover without
skipping:

- **RUN A, collect**, scheduled for 03:30Z, 09:30Z and 19:30Z (GitHub starts scheduled runs
  hours late; the 03:30Z pass exists to absorb that): mirror the press-release corpus, normalize Lane 1,
  update the deterministic phrase ledger, submit/cache extraction work, redact the published view,
  and refresh `data-latest`.
- **RUN B, assemble**, scheduled for 05:30Z, 11:30Z and 21:30Z: select the oldest ready day, cluster and distill,
  run the blocking verifier and symmetry audit, render the static site, persist state, and commit
  the derived/site output for Vercel.
- **RUN C, post**, after a successful RUN B: when enabled, sign in to both accounts before posting
  either thread, refresh the signed post archive, and commit the posting manifests and rendered
  archive. A failure partway through can still leave one party posted; the manifest records it and
  the dead-man alert fires.

The exact scheduler may start late. Health is read from manifests and advancing data, never from a
green workflow badge alone. See `docs/07-OPERATIONS.md` for health thresholds and incident
playbooks.

## State and reproducibility

- `data/raw/`, the upstream mirror's month files as of the latest collect, which overwrites them;
  published in `raw.tar.gz` on `data-latest`
- `data/state/`, normalized statements, extraction cache, and phrase ledger; published in
  `state.tar.gz` on `data-latest`
- `data/derived/`, small committed manifests and public JSON
- `site/public/`, committed static site generated from the derived record

`data-latest` is one rolling release. Each run replaces its files, and no dated or earlier copy is
kept. To cite or re-check a number later, keep your own copy of the assets and their SHA-256 files.
Each collect manifest in `data/derived/manifest/` records the upstream commit and the SHA-256 of every
month file that run read.

Production is pinned to Python 3.12.10. On the Windows operator machine the configured interpreter is
`C:\ProgramData\miniconda3\python.exe`.

### What anyone can run

These need no secret. The first two and the last need both `data-latest` assets and their `.sha256` files in
`release-assets/`.

```text
python -m pipeline.release_provenance verify release-assets/state.tar.gz release-assets/raw.tar.gz
python -m pipeline.archive_restore release-assets --checkout .
python scripts/reproduce_subset.py
python scripts/quarterly_restore_drill.py release-assets --salt-free
```

The last line is the salt-free restore drill (Audit C, 2026-12-22): from a clean clone it verifies
provenance, restores through the allowlist and proves every restored file is byte-identical to its
archive member. Its report says `complete: false` and names the two steps only GitHub can run.

The restored `data/raw/` and `data/state/statements.jsonl.gz` hold the statements in plain JSON, so
offices, releases, and phrases can also be counted with your own code.

### What needs `PRIVACY_SALT`

These stop with `PRIVACY_SALT is not set` on any other machine. The salt keys the list of withheld
private names. Publishing it would let a reader test names against that list, so it is held only as a
GitHub Actions secret.

```powershell
# Rebuild the derived JSON from the restored raw mirror twice and compare the two results:
& 'C:\ProgramData\miniconda3\python.exe' pipeline/rebuild.py

# The same, once, without the comparison:
& 'C:\ProgramData\miniconda3\python.exe' pipeline/rebuild.py --once

# Verify that release files contain no admitted private-name form:
& 'C:\ProgramData\miniconda3\python.exe' -m pipeline.redact --check data/raw data/state data/reference

# Render the site:
& 'C:\ProgramData\miniconda3\python.exe' pipeline/site.py
```

The test suite runs without the salt in its hermetic mode, against an invented privacy list (it needs the
packages in `requirements-test.lock`):

```powershell
& 'C:\ProgramData\miniconda3\python.exe' tests/run_tests.py --hermetic
```

The few tests that need the real list are reported as skipped there and run on GitHub.

Published release assets are a privacy-redacted view. The project's own append-only archive
was on a drive that failed on 2026-11-30 and was not recovered
([`docs/07-OPERATIONS.md`](docs/07-OPERATIONS.md)). Checksum verification, clean-clone restore, and
environment details are in [`docs/32-RELEASE-PROVENANCE.md`](docs/32-RELEASE-PROVENANCE.md).
The release on GitHub is overwritten in place; dated, encrypted daily copies kept on the operator
machine and a second machine are described in `scripts/ops/daily-backup/RESTORE.md` (the backup job
is written but runs only once it is installed).

What the restore drill proves, and where (Audit C, 2026-12-22):

| Step | Needs the privacy salt? | Where it runs |
|---|---|---|
| 1. Clean clone | No | Anywhere (`--salt-free`) |
| 2. Each asset matches its published `.sha256` | No | Anywhere |
| 3. Allowlisted restore into the clone | No | Anywhere |
| 4. Every restored file byte-identical to its archive member; one restored-tree SHA-256 | No | Anywhere |
| 5. Privacy redaction check (`python -m pipeline.redact --check data/raw data/state data/reference`) | **Yes** | GitHub Actions only (`restore-drill.yml`) |
| 6. Deterministic rebuild, twice, byte-identical (`pipeline/rebuild.py`) | **Yes** | GitHub Actions only (`restore-drill.yml`) |

The salt exists only as the `PRIVACY_SALT` Actions secret, so steps 5 and 6 cannot run on any
other computer: the rebuild runs the phrase engine, whose privacy gate is fail-closed without it.
A `--salt-free` report says `complete: false` and names steps 5 and 6. Without `--salt-free` and
without the salt, the drill refuses before restoring anything.

## Operational controls

- `POSTING_ENABLED` is the outbound Bluesky kill switch. Off means no authentication or posting.
- `LLM_VOICE_ENABLED` is the metered composite-voice switch. Off selects the deterministic fallback.
- The code-side monthly voice ceiling is below the separate Console hard cap.
- A verifier failure drops the claim or selects a deterministic fallback; it is never hand-patched.
- Source outages skip and log; asymmetric or partial posting triggers the dead-man path.

Do not run `pipeline/post_bluesky.py` to preview a thread: even a gated local run writes post
manifests. Import and call the pure `build_thread()` helper instead.

## Configuration and secrets

Runtime secrets live only in GitHub Actions. Their names are documented in the workflow files;
values, the ntfy topic, credentials, and app passwords never belong in this repository. The project's
own rebuild needs one of them, `PRIVACY_SALT`; see "State and reproducibility" for what runs without
it, and the restore drill table for which drill steps run where. Posting and the optional model voice are separate outbound capabilities.
