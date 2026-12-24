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

THE SWAP (2026-12-24). `publish` used to call `gh release upload --clobber` on the live name, so a run
killed mid-upload left the only copy deleted, and the next collect then started from nothing. Now the
new file goes up as `incoming-<name>`, its digest is checked, and only then is the old asset deleted
and the new one renamed. Killed at any point, the release still holds one complete copy: `fetch`
reads the holding name when the live one is missing. The old copy is not kept afterwards, because an
older state can hold a name that has since been suppressed. `publish` also refuses an archive under
half the size of the one it would replace; `--allow-shrink` is for a person who has checked why.

THREE OUTCOMES, NAMED. `fetch` exits 0 when the release does not exist (HTTP 404 on every
attempt, in a checkout with no published days: a true first run) or when every asset arrived and matches the SHA-256 GitHub reports for it; anything else is an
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
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TAG = "data-latest"
EXPECTED = ("state.tar.gz", "raw.tar.gz")
ATTEMPTS = 3
PAUSE_SECONDS = (15, 60)
INCOMING = "incoming-"
MIN_SIZE_SHARE = 0.5
PUBLISHED_DAYS = Path(__file__).resolve().parents[1] / "data" / "derived" / "days"


def gh(args: list[str]) -> tuple[int, str, str]:
    done = subprocess.run(["gh", *args], capture_output=True, text=True)
    return done.returncode, done.stdout, done.stderr


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return "sha256:" + digest.hexdigest()


def _repo() -> str:
    return os.environ.get("GITHUB_REPOSITORY") or "{owner}/{repo}"


def assets(run=gh) -> dict[str, dict] | None:
    """{asset name: {id, digest, size}}, or None when the release does not exist. Raises on anything
    else."""
    code, out, err = run(["api", f"repos/{_repo()}/releases/tags/{TAG}"])
    if code == 0:
        return {row["name"]: {"id": row["id"], "digest": row.get("digest") or "", "size": row.get("size") or 0}
                for row in json.loads(out).get("assets") or []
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


def _sidecar_names(path: Path, archive: Path) -> bool:
    return path.is_file() and path.read_text(encoding="ascii", errors="replace").split()[:1] == \
        [sha256(archive).removeprefix("sha256:")]


def _settle(directory: Path) -> None:
    """Finish, locally, a swap that a killed run left half done on the release."""
    for name in EXPECTED:
        live, incoming = directory / name, directory / (INCOMING + name)
        if not live.is_file() and incoming.is_file():
            print(f"::warning::{name} was left mid-swap by an earlier run; using its verified new copy")
            incoming.replace(live)
        side, incoming_side = directory / f"{name}.sha256", directory / f"{INCOMING}{name}.sha256"
        if live.is_file() and not _sidecar_names(side, live) and _sidecar_names(incoming_side, live):
            incoming_side.replace(side)
    for left in directory.glob(INCOMING + "*"):
        left.unlink()


def fetch(directory: Path, *, run=gh, sleep=time.sleep, published_days: Path = PUBLISHED_DAYS) -> int:
    seen_404 = 0

    def once():
        nonlocal seen_404
        # Read again on every attempt: another job may be replacing the assets right now.
        held = assets(run)
        if held is None:
            seen_404 += 1
            raise RuntimeError(f"GitHub says {TAG} does not exist (HTTP 404)")
        for name in EXPECTED:
            if name not in held and INCOMING + name not in held:
                print(f"::warning::the {TAG} release holds no {name}; continuing with what it has")
        if not held:
            return None
        code, _out, err = run(["release", "download", TAG, "--dir", str(directory), "--clobber"])
        if code != 0:
            raise RuntimeError(f"download failed: {err.strip()[:200]}")
        for name, row in held.items():
            path = directory / name
            if not path.is_file():
                raise RuntimeError(f"{name} did not arrive")
            if row["digest"] and sha256(path) != row["digest"]:
                raise RuntimeError(f"{name} does not match the digest GitHub reports")
            if not row["digest"] and path.stat().st_size != row["size"]:
                raise RuntimeError(f"{name} is not the size GitHub reports")
        _settle(directory)
        print(f"[release] fetched and verified {len(held)} asset(s)")
        return None

    error = _attempts(once, sleep=sleep)
    if error and seen_404 == ATTEMPTS and not any(published_days.glob("*.json")):
        print(f"[release] {TAG} does not exist and no day was ever published: this is a first run")
        return 0
    if error:
        print(f"::error::{TAG} could not be fetched ({error}). Refusing to continue as "
              f"if there were no prior state: the next upload would replace the good copy.")
        return 1
    return 0


def publish(paths: list[Path], *, run=gh, sleep=time.sleep, allow_shrink: bool = False) -> int:
    def edit(method: str, asset: dict, *extra: str) -> None:
        code, _out, err = run(["api", "-X", method, f"repos/{_repo()}/releases/assets/{asset['id']}", *extra])
        if code != 0:
            raise RuntimeError(f"{method} on a release asset failed: {err.strip()[:200]}")

    def rename(asset: dict, name: str) -> None:
        edit("PATCH", asset, "-f", f"name={name}")

    wanted = {path.name: sha256(path) for path in paths}

    def once():
        held = assets(run) or {}
        for path in paths:
            old = held.get(path.name)
            if old is None and INCOMING + path.name in held:
                # The only complete copy sits under the holding name. Give it back its own name
                # first, so the upload below cannot delete it.
                rename(held[INCOMING + path.name], path.name)
        with tempfile.TemporaryDirectory(dir=paths[0].resolve().parent) as staging:
            staged = []
            for path in paths:
                target = Path(staging) / (INCOMING + path.name)
                try:
                    os.link(path, target)
                except OSError:
                    shutil.copyfile(path, target)
                staged.append(str(target))
            code, _out, err = run(["release", "upload", TAG, *staged, "--clobber"])
        if code != 0:
            raise RuntimeError(f"upload failed: {err.strip()[:200]}")
        held = assets(run) or {}
        for name, digest in wanted.items():
            new = held.get(INCOMING + name)
            if new is None:
                raise RuntimeError(f"{name} is not on the release after the upload")
            if new["digest"] != digest:
                raise RuntimeError(f"{name} on the release is not the file that was uploaded")
        for name in wanted:
            if name in held:
                edit("DELETE", held[name])
            rename(held[INCOMING + name], name)
        held = assets(run) or {}
        for name, digest in wanted.items():
            if held.get(name, {}).get("digest") != digest:
                raise RuntimeError(f"{name} is not in place after the swap")
        print(f"[release] published and verified {', '.join(wanted)}")
        return None

    if not allow_shrink:
        try:
            held = assets(run) or {}
        except (RuntimeError, ValueError):
            held = {}                       # the attempts below meet and report the same fault
        for path in paths:
            old = held.get(path.name, {}).get("size") or 0
            new = path.stat().st_size
            if path.name in EXPECTED and new < old * MIN_SIZE_SHARE:
                print(f"::error::{path.name} is {new:,} bytes and would replace {old:,}. Refusing: a "
                      f"state this much smaller is a broken build until someone checks it.")
                return 1

    error = _attempts(once, sleep=sleep)
    if error:
        print(f"::error::{TAG} was not updated ({error}). The previous copy, or a complete new one "
              f"under {INCOMING}*, is still on the release.")
        return 1
    return 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "fetch":
        return fetch(Path(argv[1]))
    if len(argv) >= 2 and argv[0] == "publish":
        names = [value for value in argv[1:] if value != "--allow-shrink"]
        return publish([Path(value) for value in names], allow_shrink="--allow-shrink" in argv)
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
