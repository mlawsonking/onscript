"""Push this job's commit to main, past the rule that requires tests.

WHY THIS EXISTS. A ruleset that requires the `hermetic` check refuses every direct push to main that has not
passed it, and that is how collect, assemble and post save the day. GitHub lets a deploy key past such a rule
but not the token a job is given. So the push uses a deploy key kept as the Actions secret DAILY_PUSH_KEY.
Only the three commit steps receive it; it is a file for the length of one push, and it is never printed.

TRANSITION (docs/37 rule 4). Without the secret this pushes with the job's token, exactly as before, so the
change is safe to merge first. With the secret, a key that GitHub refuses falls back to the token with a
warning: before the rule is on, a bad key costs nothing; after it, the token is refused too and the step
fails, which pages.

THE RACE. A commit landing on main mid-run rejects the push. Rebase and push once more; a failure after that
is real (the history of this line is in collect.yml).

    python scripts/push_main.py          # in a checkout whose `main` holds the new commit
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

# https://api.github.com/meta, read 2026-12-27. Pinned, so the key is only ever offered to GitHub.
GITHUB_HOST_KEY = "github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl"


def _git(*args: str, env: dict | None = None) -> bool:
    return subprocess.run(["git", *args], env=env).returncode == 0


def _push(remote: str, env: dict) -> bool:
    if _git("push", remote, "main", env=env):
        return True
    return _git("pull", "--rebase", "--autostash", "origin", "main", env=env) and _git("push", remote, "main", env=env)


def ssh_command(folder: Path, key: str) -> str:
    """Write the key and the pinned host where only this user can read them; return the ssh command."""
    key_file, hosts = folder / "key", folder / "known_hosts"
    with os.fdopen(os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", newline="\n") as fh:
        fh.write(key.replace("\r\n", "\n").strip() + "\n")
    hosts.write_text(GITHUB_HOST_KEY + "\n", encoding="utf-8")
    return (f'ssh -i "{key_file.as_posix()}" -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=30 '
            f'-o StrictHostKeyChecking=yes -o UserKnownHostsFile="{hosts.as_posix()}"')


def main(*, key_remote: str | None = None) -> int:
    env = dict(os.environ)
    key = env.pop("DAILY_PUSH_KEY", "").strip()
    if key:
        remote = key_remote or f"git@github.com:{env.get('GITHUB_REPOSITORY', '')}.git"
        with tempfile.TemporaryDirectory() as folder:
            if _push(remote, {**env, "GIT_SSH_COMMAND": ssh_command(Path(folder), key)}):
                print("pushed to main with the daily push key")
                return 0
        print("::warning::the daily push key was refused; trying the job's own token")
    if _push("origin", env):
        print("pushed to main with the job's own token")
        return 0
    print("::error::nothing was pushed to main: this run's day is not saved")
    return 1


if __name__ == "__main__":
    sys.exit(main())
