"""Audit C: the restore drill finishes on a computer without the privacy salt, proves only what it
can (clean clone, provenance, allowlisted restore, byte fidelity) and names the two steps that need
the salt instead of claiming them.

The state archive carries the real committed date-effective roster, which the restore must leave to
the repository (repository authority), beside a runtime roster.json, the one reference file it
merges, so both merge paths run on production-shaped input (docs/37 rule 2).
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline import restore_drill  # noqa: E402


def _scrubbed_env() -> dict:
    return {k: v for k, v in os.environ.items()
            if k not in ("PRIVACY_SALT", "PRIVACY_TEST_SALT", "PRIVACY_SALT_FILE")}


def _make_assets(where: Path) -> dict:
    where.mkdir(parents=True, exist_ok=True)
    committed = (ROOT / "data" / "reference" / "date-effective-roster.json").read_bytes()
    contents = {
        "raw.tar.gz": {"data/raw/congress-press/2026-12.jsonl": b'{"id": 1}\n{"id": 2}\n'},
        "state.tar.gz": {"data/state/ledger/meta.json": b'{"v": 1}\n',
                         "data/reference/roster.json": b'{"members": []}\n',
                         "data/reference/date-effective-roster.json": committed},
    }
    for name, files in contents.items():
        path = where / name
        with tarfile.open(path, "w:gz") as bundle:
            for member, data in files.items():
                info = tarfile.TarInfo(member)
                info.size = len(data)
                bundle.addfile(info, io.BytesIO(data))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        (where / f"{name}.sha256").write_text(f"{digest}  {name}\n", encoding="utf-8")
    return contents


def _clean_repo(where: Path) -> Path:
    where.mkdir(parents=True, exist_ok=True)
    run = lambda *a: subprocess.run(["git", *a], cwd=where, check=True, capture_output=True)  # noqa: E731
    run("init", "-q")
    (where / "README").write_text("x\n", encoding="utf-8")
    run("add", "README")
    run("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "init")
    return where


def test_salt_free_drill_restores_proves_fidelity_and_names_the_salt_steps():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        contents = _make_assets(tmp / "assets")
        repo = _clean_repo(tmp / "clone")
        report = restore_drill.run_drill(repo, tmp / "assets", salt_free=True)
        assert report["mode"] == "salt_free" and report["complete"] is False
        assert "rebuild" not in report, "a salt-free report must not carry a rebuild it did not run"
        fidelity = report["restore"]["fidelity"]
        assert fidelity["identical"] is True and fidelity["files_checked"] == 3
        names = [s["command"] for s in report["not_run_need_salt"]]
        assert names == ["python -m pipeline.redact --check data/raw data/state data/reference",
                         "python pipeline/rebuild.py"]
        assert report["salt_required_steps_run_in"] == ".github/workflows/restore-drill.yml"
        for archive in contents.values():
            for member, data in archive.items():
                if member == "data/reference/date-effective-roster.json":
                    assert not (repo / member).exists(), "a repository-authority file was restored"
                    continue
                assert (repo / member).read_bytes() == data
        assert any("IGNORED" in n for n in report["restore"]["repository_authority_notices"])
        # Two independent restores of the same assets agree on the tree hash.
        repo2 = _clean_repo(tmp / "clone2")
        again = restore_drill.run_drill(repo2, tmp / "assets", salt_free=True)
        assert again["restore"]["fidelity"]["restored_tree_sha256"] == fidelity["restored_tree_sha256"]


def test_fidelity_catches_a_restored_file_that_differs_from_its_archive():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        _make_assets(tmp / "assets")
        repo = _clean_repo(tmp / "clone")
        report = restore_drill.run_drill(repo, tmp / "assets", salt_free=True)
        restored = [k for k in ("data/raw/congress-press/2026-12.jsonl", "data/state/ledger/meta.json",
                                "data/reference/roster.json")]
        (repo / "data/state/ledger/meta.json").write_bytes(b'{"v": 2}\n')
        (repo / "data/raw/congress-press/2026-12.jsonl").unlink()
        check = restore_drill.verify_restored((tmp / "assets").resolve(), repo.resolve(), restored)
        assert check["identical"] is False
        assert check["mismatched"] == ["data/state/ledger/meta.json"]
        assert check["missing"] == ["data/raw/congress-press/2026-12.jsonl"]
        assert report["restore"]["fidelity"]["identical"] is True


def test_without_salt_the_full_drill_refuses_before_touching_anything_and_salt_free_passes():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        _make_assets(tmp / "assets")
        repo = _clean_repo(tmp / "clone")
        full = subprocess.run([sys.executable, "scripts/quarterly_restore_drill.py", str(tmp / "assets"),
                               "--checkout", str(repo)], cwd=ROOT, env=_scrubbed_env(),
                              capture_output=True, text=True, encoding="utf-8")
        assert full.returncode == 2, full.stdout + full.stderr
        out = json.loads(full.stdout)
        assert out["passed"] is False and "--salt-free" in out["error"] and "restore-drill.yml" in out["error"]
        assert not (repo / "data").exists(), "the refused drill must not have restored anything"
        free = subprocess.run([sys.executable, "scripts/quarterly_restore_drill.py", str(tmp / "assets"),
                               "--checkout", str(repo), "--salt-free"], cwd=ROOT, env=_scrubbed_env(),
                              capture_output=True, text=True, encoding="utf-8")
        assert free.returncode == 0, free.stdout + free.stderr
        rep = json.loads(free.stdout)
        assert rep["passed"] is True and rep["complete"] is False and "not run" in rep["verdict"]


def test_salt_free_drill_still_rejects_tampered_assets():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        _make_assets(tmp / "assets")
        repo = _clean_repo(tmp / "clone")
        blob = bytearray((tmp / "assets" / "raw.tar.gz").read_bytes())
        blob[len(blob) // 2] ^= 1
        (tmp / "assets" / "raw.tar.gz").write_bytes(bytes(blob))
        try:
            restore_drill.run_drill(repo, tmp / "assets", salt_free=True)
        except ValueError as error:
            assert "provenance failed: raw.tar.gz" in str(error)
        else:
            raise AssertionError("a tampered asset passed the salt-free drill")


def test_the_ci_workflow_runs_exactly_the_salt_steps_the_drill_names():
    wf = (ROOT / ".github" / "workflows" / "restore-drill.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch" in wf and "schedule:" not in wf, "dispatch-only until Michael decides"
    assert "PRIVACY_SALT: ${{ secrets.PRIVACY_SALT }}" in wf
    for step in restore_drill.SALT_REQUIRED_STEPS:
        assert step["command"].replace("python ", "") in wf, step["command"]
    assert "scripts/quarterly_restore_drill.py" in wf
