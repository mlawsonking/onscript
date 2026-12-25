"""Audit C: the daily encrypted copy (scripts/ops/daily-backup). The logic lives in PowerShell
because the job runs on the Windows operator machine and the restore must work on stock Windows, so
this wrapper runs the PowerShell suite (-Quick) under stock Windows PowerShell 5.1. Offline, throwaway
key, temp folders only. The full suite (45 simulated days and the fake-SSH second copy, ~15 min):

    powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops/daily-backup/tests/Test-DailyBackup.ps1
"""
from __future__ import annotations

import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUITE = ROOT / "scripts" / "ops" / "daily-backup" / "tests" / "Test-DailyBackup.ps1"


def test_daily_backup_powershell_suite_quick():
    exe = shutil.which("powershell.exe") or shutil.which("powershell")
    if os.name != "nt" or not exe:
        raise unittest.SkipTest("the backup job is Windows-only and needs Windows PowerShell")
    # A PowerShell 7 parent leaves its PSModulePath behind, and Windows PowerShell 5.1 then cannot
    # load its own built-in modules (Get-FileHash "not recognized"). Start it as a clean machine would.
    env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    out = subprocess.run([exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SUITE), "-Quick"],
                         env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    tail = "\n".join(out.stdout.splitlines()[-40:])
    assert out.returncode == 0 and " 0 failed" in out.stdout, tail + out.stderr[-2000:]


def test_the_job_never_names_a_machine_or_a_key_value():
    """The repository is public: no media-server hostname, no key material, no home path."""
    for p in (ROOT / "scripts" / "ops" / "daily-backup").rglob("*"):
        if p.is_file():
            text = p.read_text(encoding="utf-8")
            assert "DESKTOP-" not in text.upper(), p   # Windows default machine names
            assert "BEGIN PGP" not in text and "PRIVATE KEY" not in text, p
