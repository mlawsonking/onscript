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

Open PowerShell in the `_restore-tools` folder of the backup location and run (one line):

    powershell -NoProfile -ExecutionPolicy Bypass -File .\Restore-OnScriptBackup.ps1 -KeyFile C:\path\daily-backup.key -OutDir C:\restore-here

It picks the newest set (add `-Date 2026-12-21` for another), runs the full check, decrypts, and
prints each restored file's size and SHA-256. The output folder then holds `raw.tar.gz`,
`state.tar.gz` and their `.sha256` files, byte-identical to what the release published that day.
`-VerifyOnly` checks every set and writes nothing. If the set is elsewhere, add `-BackupRoot`.

Exit code 0 means restored and verified. Anything else means nothing trustworthy was written; the
message names the file and the problem ("WRONG KEY" means the key does not belong to this set).

## Restore with openssl (macOS, Linux, Git Bash)

    cd 2026-12-21
    sha256sum -c SHA256SUMS          # macOS: shasum -a 256 -c SHA256SUMS
    for f in raw.tar.gz state.tar.gz; do
      openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 -pass file:/path/daily-backup.key -in $f.enc -out /restore/$f
    done
    sha256sum /restore/*.tar.gz      # compare with "sha256" in MANIFEST.json

This path checks the ciphertext against `SHA256SUMS` and the plaintext against `MANIFEST.json`, but
not `MANIFEST.json` against its encrypted copy; the PowerShell script does all three.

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
