"""The daily jobs can save past a required-tests rule, and lose nothing before the key exists."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("push_main", ROOT / "scripts" / "push_main.py")
push_main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(push_main)
WORKFLOWS = ROOT / ".github" / "workflows"
KEY = "-----BEGIN FAKE KEY-----\r\nnot a key\r\n-----END FAKE KEY-----"


def _git(where, *args):
    return subprocess.run(["git", "-C", str(where), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


_TEMPLATE = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)


def _template() -> Path:
    """Built once and copied: starting git a dozen times per case is slow on a busy Windows machine."""
    root = Path(_TEMPLATE.name)
    if (root / "ready").exists():
        return root
    hub, job = root / "hub.git", root / "job"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(hub)], check=True)
    subprocess.run(["git", "clone", "-q", str(hub), str(job)], check=True, capture_output=True)
    with (job / ".git" / "config").open("a", encoding="utf-8") as fh:
        fh.write("[user]\n\tname = t\n\temail = t@t\n")
    _git(job, "checkout", "-q", "-B", "main")
    (job / "a").write_text("1")
    _git(job, "add", "a"), _git(job, "commit", "-qm", "base"), _git(job, "push", "-q", "origin", "main")
    shutil.copytree(job, root / "other")
    (job / "day").write_text("1")
    _git(job, "add", "day"), _git(job, "commit", "-qm", "data: collect")
    (root / "ready").touch()
    return root


@contextlib.contextmanager
def _checkout():
    """A bare "GitHub", a job's checkout one commit ahead of it, and somebody else's checkout."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root = Path(d) / "case"
        shutil.copytree(_template(), root)
        for name in ("job", "other"):
            _git(root / name, "remote", "set-url", "origin", str(root / "hub.git"))
        yield root / "hub.git", root / "job", root / "other"


def _run(job, key=None, **kw):
    before, env = os.getcwd(), os.environ.get("DAILY_PUSH_KEY")
    out = io.StringIO()
    try:
        os.chdir(job)
        os.environ.pop("DAILY_PUSH_KEY", None)
        if key is not None:
            os.environ["DAILY_PUSH_KEY"] = key
        with contextlib.redirect_stdout(out):
            code = push_main.main(**kw)
    finally:
        os.chdir(before)
        os.environ.pop("DAILY_PUSH_KEY", None)
        if env is not None:
            os.environ["DAILY_PUSH_KEY"] = env
    return code, out.getvalue()


def _hub_log(hub):
    return _git(hub, "log", "--format=%s", "main").splitlines()


def test_without_the_key_the_job_pushes_as_it_always_did():
    for key in (None, "", "  \n"):          # an Actions secret that does not exist arrives as ""
        with _checkout() as (hub, job, _other):
            code, out = _run(job, key)
            assert code == 0 and "own token" in out and _hub_log(hub)[0] == "data: collect"


def test_with_the_key_it_pushes_through_the_key_and_prints_none_of_it():
    with _checkout() as (hub, job, _other):
        _git(job, "remote", "set-url", "--push", "origin", str(job / "nowhere"))      # the token's way is shut
        code, out = _run(job, KEY, key_remote=str(hub))
        assert code == 0 and "with the daily push key" in out and "FAKE" not in out
        assert _hub_log(hub)[0] == "data: collect"


def test_a_commit_landing_mid_run_is_rebased_over_with_a_dirty_tree():
    for kw, key in (({}, None), ("hub", KEY)):
        with _checkout() as (hub, job, other):
            (other / "b").write_text("1")
            _git(other, "add", "b"), _git(other, "commit", "-qm", "docs"), _git(other, "push", "-q", "origin", "HEAD:main")
            (job / "a").write_text("left dirty by the run")
            code, _out = _run(job, key, **({"key_remote": str(hub)} if kw else {}))
            assert code == 0 and _hub_log(hub)[:2] == ["data: collect", "docs"]


def test_a_refused_key_falls_back_with_a_warning_and_a_refused_job_fails():
    with _checkout() as (hub, job, _other):
        code, out = _run(job, KEY, key_remote=str(job / "nowhere"))
        assert code == 0 and "::warning::" in out and _hub_log(hub)[0] == "data: collect"
    with _checkout() as (hub, job, _other):
        _git(job, "remote", "set-url", "--push", "origin", str(job / "nowhere"))
        code, out = _run(job, KEY, key_remote=str(job / "nowhere"))
        assert code == 1 and "::error::" in out and _hub_log(hub)[0] == "base"


def test_the_key_file_is_private_whole_and_offered_only_to_github():
    with tempfile.TemporaryDirectory() as d:
        command = push_main.ssh_command(Path(d), KEY)
        written = (Path(d) / "key").read_bytes()
        assert written == KEY.replace("\r\n", "\n").encode() + b"\n"        # ssh rejects CRLF and a missing newline
        if os.name != "nt":
            assert (Path(d) / "key").stat().st_mode & 0o077 == 0
        assert "StrictHostKeyChecking=yes" in command and "IdentitiesOnly=yes" in command
        assert (Path(d) / "known_hosts").read_text().startswith("github.com ssh-ed25519 ")


def test_only_the_three_commit_steps_hold_the_key():
    for path in WORKFLOWS.glob("*.yml"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*git push", text, re.M), path.name     # every push goes through the script
        steps = [s for s in re.split(r"(?m)^      - ", text) if "DAILY_PUSH_KEY" in s]
        if path.stem in ("collect", "assemble", "post"):
            assert len(steps) == 1 and "python scripts/push_main.py" in steps[0] and "git commit" in steps[0]
        else:
            assert not steps, path.name


def test_the_rule_requires_the_check_that_every_pull_request_runs():
    rule = json.loads((ROOT / "docs" / "ops" / "required-tests-ruleset.json").read_text(encoding="utf-8"))
    checks = [c["context"] for r in rule["rules"] for c in r["parameters"]["required_status_checks"]]
    tests = (WORKFLOWS / "tests.yml").read_text(encoding="utf-8")
    assert checks == ["hermetic"] and "\n  hermetic:\n" in tests
    assert [a["actor_type"] for a in rule["bypass_actors"]] == ["DeployKey"]
    # The key passes the tests rule only: deleting or rewriting main stays forbidden to it.
    assert {r["type"] for r in rule["rules"]} == {"required_status_checks"}
