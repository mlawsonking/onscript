"""Move the rolling `data-latest` assets, and never mistake a failed transfer for an empty one.

WHY THIS EXISTS. Two one-liners used to do this job, and each turned a network error into a
normal-looking result:
  * `gh release download ... || echo "no prior state (first run)"` in collect.yml. A 502 read as a
    first run, so the run started without the extraction cache and then uploaded that emptier state
    over the good one, green.
  * `gh release upload ... --clobber || true` in assemble.yml. gh deletes the old asset BEFORE it
    uploads the new one ("If the upload fails, the original assets will be lost", gh's own help),
    so a failed upload left the release with no state asset at all, green, with nobody paged.
The release holds one copy and no history, so neither loss could be undone from it.

THREE OUTCOMES, NAMED. `fetch` exits 0 when the release does not exist (HTTP 404, a true first run)
or when every asset arrived and matches the SHA-256 GitHub reports for it; anything else is an
unknown state and exits 1 after its retries. `publish` exits 0 only when GitHub reports the digest
of the very file that was uploaded.

DAY ONE (docs/37 rule 4). The release exists today with four assets, so the first run takes the
ordinary path. A release that lost its state asset under the old upload is still fetched: what is
there comes down, what is missing is named, and collect rebuilds it.

    python scripts/release_state.py fetch data/_restore
    python scripts/release_state.py publish state.tar.gz state.tar.gz.sha256
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

TAG = "data-latest"
EXPECTED = ("state.tar.gz", "raw.tar.gz")
ATTEMPTS = 3
PAUSE_SECONDS = (15, 60)


def gh(args: list[str]) -> tuple[int, str, str]:
    done = subprocess.run(["gh", *args], capture_output=True, text=True)
    return done.returncode, done.stdout, done.stderr


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return "sha256:" + digest.hexdigest()


def assets(run=gh) -> dict[str, str] | None:
    """{asset name: digest}, or None when the release does not exist. Raises on anything else."""
    repo = os.environ.get("GITHUB_REPOSITORY") or "{owner}/{repo}"
    code, out, err = run(["api", f"repos/{repo}/releases/tags/{TAG}"])
    if code == 0:
        return {row["name"]: row.get("digest") or "" for row in json.loads(out).get("assets") or []
                if row.get("state", "uploaded") == "uploaded"}
    if "HTTP 404" in err:
        return None
    raise RuntimeError(f"cannot read the release: {err.strip()[:200]}")


def _attempts(action, *, sleep) -> str | None:
    """Run `action` until it returns. Returns None on success, or the last error."""
    error = None
    for attempt in range(ATTEMPTS):
        try:
            return action()
        except (RuntimeError, OSError, ValueError) as exc:
            error = str(exc)
            print(f"[release] attempt {attempt + 1} of {ATTEMPTS} failed: {error}", flush=True)
            if attempt + 1 < ATTEMPTS:
                sleep(PAUSE_SECONDS[min(attempt, len(PAUSE_SECONDS) - 1)])
    return error


def fetch(directory: Path, *, run=gh, sleep=time.sleep) -> int:
    def once():
        # Read again on every attempt: another job may be replacing the assets right now.
        held = assets(run)
        if held is None:
            print(f"[release] {TAG} does not exist: this is a first run")
            return None
        for name in EXPECTED:
            if name not in held:
                print(f"::warning::the {TAG} release holds no {name}; continuing with what it has")
        if not held:
            return None
        code, _out, err = run(["release", "download", TAG, "--dir", str(directory), "--clobber"])
        if code != 0:
            raise RuntimeError(f"download failed: {err.strip()[:200]}")
        for name, digest in held.items():
            path = directory / name
            if not path.is_file():
                raise RuntimeError(f"{name} did not arrive")
            if digest and sha256(path) != digest:
                raise RuntimeError(f"{name} does not match the digest GitHub reports")
        print(f"[release] fetched and verified {len(held)} asset(s)")
        return None

    error = _attempts(once, sleep=sleep)
    if error:
        print(f"::error::{TAG} exists but could not be fetched ({error}). Refusing to continue as "
              f"if there were no prior state: the next upload would replace the good copy.")
        return 1
    return 0


def publish(paths: list[Path], *, run=gh, sleep=time.sleep) -> int:
    def once():
        code, _out, err = run(["release", "upload", TAG, *[str(p) for p in paths], "--clobber"])
        if code != 0:
            raise RuntimeError(f"upload failed: {err.strip()[:200]}")
        held = assets(run) or {}
        for path in paths:
            if path.name not in held:
                raise RuntimeError(f"{path.name} is not on the release after the upload")
            if held[path.name] and held[path.name] != sha256(path):
                raise RuntimeError(f"{path.name} on the release is not the file that was uploaded")
        print(f"[release] published and verified {', '.join(p.name for p in paths)}")
        return None

    error = _attempts(once, sleep=sleep)
    if error:
        print(f"::error::{TAG} was not updated ({error}). gh removes the old asset first, so the "
              f"release may now lack: {', '.join(p.name for p in paths)}")
        return 1
    return 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "fetch":
        return fetch(Path(argv[1]))
    if len(argv) >= 2 and argv[0] == "publish":
        return publish([Path(value) for value in argv[1:]])
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
