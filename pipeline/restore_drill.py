"""Run the quarterly release restore and deterministic rebuild drill.

Audit C (2026-12-22) split the drill by what each step needs:

SALT-FREE steps run anywhere, on a clean computer with only a clean clone and the two release
assets, and are what `--salt-free` runs and reports:
  1. clean clone: no tracked file differs from HEAD;
  2. asset provenance: each asset matches its published .sha256 sidecar;
  3. allowlisted restore of both archives into the clone;
  4. restore fidelity: every runtime file the restore wrote is byte-identical to its archive member
     (SHA-256 per file), and the restored tree gets one SHA-256 that any other machine restoring the
     same assets must reproduce.

SALT-REQUIRED steps need the PRIVACY_SALT, which exists only as a GitHub Actions secret, so they run
only in CI (`.github/workflows/restore-drill.yml`):
  5. the privacy redaction check over the restored data (`python -m pipeline.redact --check`);
  6. the deterministic rebuild, twice, with byte-identical derived trees (`pipeline/rebuild.py`):
     the rebuild runs the phrase engine, whose privacy gate is fail-closed without the salt.

A `--salt-free` report says `complete: false` and lists steps 5 and 6 by name; it never claims them.
Without `--salt-free` and without the salt, the drill refuses before touching anything.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

from . import archive_restore, release_provenance


ASSET_NAMES = ("state.tar.gz", "raw.tar.gz")
HASH_LINE = re.compile(r"derived tree hash ([AB]): ([0-9a-f]{64})$")

SALT_REQUIRED_STEPS = (
    {"step": "privacy redaction check over the restored data",
     "command": "python -m pipeline.redact --check data/raw data/state data/reference",
     "why": "the check hashes candidate name forms with PRIVACY_SALT; without it the gate is "
            "fail-closed"},
    {"step": "deterministic rebuild, twice, byte-identical derived trees",
     "command": "python pipeline/rebuild.py",
     "why": "the rebuild runs the phrase engine, whose Article XIII privacy gate needs PRIVACY_SALT"},
)
CI_WORKFLOW = ".github/workflows/restore-drill.yml"


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True, encoding="utf-8"
    )
    return result.stdout.strip()


def assert_clean_clone(root: Path) -> str:
    if _git(root, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("quarterly restore drill requires a clean tracked checkout")
    return _git(root, "rev-parse", "HEAD")


def parse_rebuild_hashes(output: str) -> tuple[str, str]:
    found = {}
    for line in output.splitlines():
        match = HASH_LINE.search(line.strip())
        if match:
            found[match.group(1)] = match.group(2)
    if set(found) != {"A", "B"}:
        raise ValueError("rebuild did not report both deterministic tree hashes")
    return found["A"], found["B"]


def verify_restored(assets_dir: Path, root: Path, restored: list[str]) -> dict:
    """Salt-free fidelity proof: each restored file equals its archive member byte for byte.

    The tree SHA-256 covers sorted (path, file SHA-256) pairs of the restored files, so two machines
    restoring the same assets must print the same value. Reads the archives again independently of
    archive_restore, so a restore that wrote the wrong bytes cannot also vouch for them."""
    restored_set = set(restored)
    member_hashes: dict[str, str] = {}
    for name in ASSET_NAMES:
        archive = assets_dir / name
        if not archive.exists():
            continue
        with tarfile.open(archive, "r:gz") as bundle:
            for member in bundle:
                key = member.name.rstrip("/")
                if member.isfile() and key in restored_set:
                    handle = bundle.extractfile(member)
                    member_hashes[key] = hashlib.sha256(handle.read() if handle else b"").hexdigest()
    mismatched, missing = [], []
    tree = hashlib.sha256()
    total_bytes = 0
    for key in sorted(restored_set):
        path = root.joinpath(*key.split("/"))
        if not path.is_file() or key not in member_hashes:
            missing.append(key)
            continue
        data = path.read_bytes()
        total_bytes += len(data)
        digest = hashlib.sha256(data).hexdigest()
        if digest != member_hashes[key]:
            mismatched.append(key)
        tree.update(f"{key}\0{digest}\n".encode("utf-8"))
    return {
        "estimator": "SHA-256 per restored file against its archive member; tree SHA-256 over "
                     "sorted path and file SHA-256 pairs",
        "files_checked": len(restored_set),
        "bytes_checked": total_bytes,
        "missing": missing,
        "mismatched": mismatched,
        "restored_tree_sha256": tree.hexdigest(),
        "identical": not missing and not mismatched,
    }


def run_drill(root: Path, assets_dir: Path, *, salt_free: bool = False) -> dict:
    root = root.resolve()
    assets_dir = assets_dir.resolve()
    commit = assert_clean_clone(root)
    assets = [assets_dir / name for name in ASSET_NAMES]
    failed = [asset.name for asset in assets if not release_provenance.verify_sidecar(asset)]
    if failed:
        raise ValueError(f"release asset provenance failed: {', '.join(failed)}")

    restore_log = io.StringIO()
    with contextlib.redirect_stdout(restore_log):
        restored = archive_restore.restore_release(assets_dir, root)
    fidelity = verify_restored(assets_dir, root, restored)
    if not fidelity["identical"]:
        raise ValueError(f"restored files differ from the archives: {len(fidelity['mismatched'])} "
                         f"mismatched, {len(fidelity['missing'])} missing")
    now = datetime.now(timezone.utc)
    report = {
        "schema_version": 2,
        "report_kind": "quarterly_restore_drill",
        "mode": "salt_free" if salt_free else "full",
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "quarter": f"{now.year}-Q{((now.month - 1) // 3) + 1}",
        "checkout_commit": commit,
        "clean_clone_verified": True,
        "assets": {
            asset.name: {
                "bytes": asset.stat().st_size,
                "sha256": release_provenance.file_sha256(asset),
                "sidecar_verified": True,
            }
            for asset in assets
        },
        "restore": {
            "files_restored": len(restored),
            "repository_authority_notices": [
                line for line in restore_log.getvalue().splitlines() if line.strip()
            ],
            "fidelity": fidelity,
        },
    }
    if salt_free:
        report["complete"] = False
        report["not_run_need_salt"] = [dict(s) for s in SALT_REQUIRED_STEPS]
        report["salt_required_steps_run_in"] = CI_WORKFLOW
        return report

    result = subprocess.run(
        [sys.executable, "pipeline/rebuild.py"],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode:
        raise RuntimeError(f"deterministic rebuild failed ({result.returncode}):\n{result.stdout}\n{result.stderr}")
    first_hash, second_hash = parse_rebuild_hashes(result.stdout)
    report["complete"] = True
    report["rebuild"] = {
        "estimator": "SHA-256 over relative path and bytes for deterministic derived JSON",
        "first_sha256": first_hash,
        "second_sha256": second_hash,
        "byte_identical": first_hash == second_hash,
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("assets_dir", type=Path)
    parser.add_argument("--checkout", type=Path, default=Path.cwd())
    parser.add_argument("--report", type=Path)
    parser.add_argument("--salt-free", action="store_true",
                        help="run only the steps that need no PRIVACY_SALT and say which were not run")
    args = parser.parse_args()
    salt_present = bool(os.environ.get("PRIVACY_SALT", "").strip())
    if not args.salt_free and not salt_present:
        print(json.dumps({"report_kind": "quarterly_restore_drill", "passed": False,
                          "error": "PRIVACY_SALT is not set, and the full drill needs it for the "
                                   "redaction check and the rebuild. On a computer without the "
                                   "salt run with --salt-free (steps 1-4); the salt steps run in "
                                   f"CI: {CI_WORKFLOW}"}, sort_keys=True))
        return 2
    try:
        report = run_drill(args.checkout, args.assets_dir, salt_free=args.salt_free)
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError, tarfile.TarError) as error:
        print(json.dumps({"report_kind": "quarterly_restore_drill", "passed": False,
                          "error": str(error)}, sort_keys=True))
        return 1
    if args.salt_free:
        report["passed"] = report["restore"]["fidelity"]["identical"]
        report["verdict"] = ("salt-free steps 1-4 passed; steps 5-6 not run (need PRIVACY_SALT)"
                             if report["passed"] else "salt-free steps failed")
    else:
        report["passed"] = report["rebuild"]["byte_identical"]
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
