# Restoring OnScript's daily encrypted copies

This file travels with every backup location, in its `_restore-tools` folder, so it can be read
when nothing else survives. A restore needs three things and nothing else:

1. A backup folder: one dated set `YYYY-MM-DD\` from either location (the data root's
   `backups\data-latest-daily\` on the main machine, or `D:\Backups\OnScript-daily\` on the media
   server). Copying a whole set folder anywhere is fine.
2. The key file (`daily-backup.key`). It is NOT stored with the copies. On the main machine it is
   `<data root>\_admin\keys\daily-backup.key`; the owner keeps a second copy off that machine. No
   key, no restore: the copies are AES-256 encrypted.
3. A computer with stock Windows PowerShell 5.1 (every Windows 10 and 11), or any computer with
   `openssl` 1.1.1 or later (macOS, Linux, Git for Windows).

No network, Python, git or privacy salt is needed to restore the files. The salt only matters for
the later step of rebuilding derived data from them (see "After the restore").

## What one set contains

| File | What it is |
|---|---|
| `raw.tar.gz.enc`, `state.tar.gz.enc` | The two `data-latest` release assets of that day, encrypted |
| `MANIFEST.json` | Date, each asset's size and SHA-256 (as published that day), the key id |
| `MANIFEST.json.enc` | The same manifest, encrypted: proves the key holder wrote it |
| `SHA256SUMS` | SHA-256 of the four files above, `sha256sum -c` format |

## Restore on Windows (stock PowerShell)

Open a NEW Windows PowerShell window (Start menu, "Windows PowerShell"; not a PowerShell 7 window),
go to the `_restore-tools` folder of the backup location, and run (one line):

    powershell -NoProfile -ExecutionPolicy Bypass -File .\Restore-OnScriptBackup.ps1 -KeyFile C:\path\daily-backup.key -OutDir C:\restore-here

It picks the newest dated set (add `-Date 2026-12-21` for another), runs the full check, decrypts,
and prints each restored file's size and SHA-256. The output folder then holds `raw.tar.gz`,
`state.tar.gz` and a `.sha256` file for each, byte-identical to what the release published that day.
`-VerifyOnly` checks every set and writes nothing. If the set is elsewhere, add `-BackupRoot`.

It prints nothing while it works. Measured on 2026-12-22 for one 0.36 GB set: about 1 minute on an
idle desktop, about 3.5 minutes on a busy one; `-VerifyOnly` about 50 seconds per set.

Exit codes: 0 restored and verified; 1 a check or decryption failed and nothing trustworthy was
written; 2 bad arguments, no dated sets found, or a non-empty output folder. The message names the
file and the problem. "WRONG KEY (or an altered MANIFEST.json)" means the key id recorded in the set
is not the key given. If the NEWEST folder is an interrupted or damaged copy, name an older good set
with `-Date`; `-VerifyOnly` lists which sets pass.

## Restore with openssl (macOS, Linux, Git Bash)

    set -e                           # stop at the first failure
    cd 2026-12-21                    # Git Bash on Windows: cd /d/Backups/OnScript-daily/2026-12-21
    sha256sum -c SHA256SUMS          # macOS: shasum -a 256 -c SHA256SUMS
    openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 -pass file:$HOME/daily-backup.key -in MANIFEST.json.enc | cmp - MANIFEST.json
    for f in raw.tar.gz state.tar.gz; do
      openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 -pass file:$HOME/daily-backup.key -in $f.enc -out ~/restore/$f
    done
    sha256sum ~/restore/*.tar.gz     # each MUST equal its "sha256" in MANIFEST.json

The `cmp` line proves `MANIFEST.json` was written by the key holder: without it, someone who swaps
`SHA256SUMS` and edits `MANIFEST.json` consistently can pass the other checks. The last comparison
is by eye: skip it and a damaged file can go unnoticed. A wrong key makes openssl print "bad
decrypt" and still leave a garbage output file; `set -e` stops the loop there, and that file must be
deleted. The PowerShell script does all of this itself.

## What the checks catch

Proven on throwaway copies (`scripts/ops/daily-backup/tests/Test-DailyBackup.ps1` in the repo):
a flipped byte, a truncated file, a missing file, a missing or swapped `SHA256SUMS`, a whole set
from another day under the wrong date, an unexpected extra file, a wrong key, and a forgery that
alters a file and recomputes every checksum (caught only by the full check, which needs the key).

## After the restore

The two files are the public, privacy-redacted `data-latest` release of that day. To put them back
under a clean clone of the repository, follow `docs/32-RELEASE-PROVENANCE.md`; the salt-free part of
the restore drill runs anywhere:

    python scripts/quarterly_restore_drill.py C:\restore-here --salt-free

Steps that need the privacy salt (the redaction check and the deterministic rebuild) run only in
GitHub Actions, through the `restore-drill` workflow.
