"""Hermetic mode belongs to the tests. No production entry point can be talked into it.

The suite can run without PRIVACY_SALT because the runner swaps a synthetic list into its own test
processes (tests/_suite.py). These tests hold the other side: the entry points production runs, in
the environment a hermetic run would give them, refuse.
"""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import _suite

ROOT = Path(__file__).resolve().parents[1]
CANARY = ("-m", "pipeline.privacy_canary")


def _production(*command: str, **extra: str) -> subprocess.CompletedProcess:
    """A production command from the checkout, on the committed list, with only `extra` set."""
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("PRIVACY_") and key != _suite.HERMETIC_ENV}
    return subprocess.run([sys.executable, *command], cwd=ROOT, env={**env, **extra},
                          capture_output=True, text=True, timeout=120)


def _entry_points(payload: Path) -> list[tuple[str, ...]]:
    # The publication canary that assemble and post run first, and the release-asset redactor.
    return [CANARY, ("-m", "pipeline.redact", "--check", "--no-cache", str(payload))]


def _payload(directory: str) -> Path:
    path = Path(directory) / "statement.json"
    path.write_text(json.dumps({"text": f"a sentence naming {_suite.SUITE_FORMS[0]} once"}),
                    encoding="utf-8")
    return path


def test_production_refuses_without_the_salt():
    with tempfile.TemporaryDirectory() as directory:
        for command in _entry_points(_payload(directory)):
            done = _production(*command)
            assert done.returncode != 0, command
            assert "PRIVACY_SALT is not set" in done.stderr, done.stderr[-500:]


def test_production_refuses_everything_a_hermetic_run_would_give_it():
    """The committed list, the suite's own salt, and the suite's own flag."""
    with tempfile.TemporaryDirectory() as directory:
        for command in _entry_points(_payload(directory)):
            done = _production(*command, PRIVACY_TEST_SALT=_suite.SUITE_SALT,
                               **{_suite.HERMETIC_ENV: "1"})
            assert done.returncode != 0, command
            assert "privacy canary mismatch" in done.stderr, done.stderr[-500:]


def test_the_refusal_is_the_salts_doing_and_not_a_broken_command():
    """The same redactor on the same payload answers when the list does match its salt."""
    with tempfile.TemporaryDirectory() as directory:
        forms = _suite.write_form_list(Path(directory))
        payload = _payload(directory)
        (Path(directory) / "roster.json").write_text('{"Z000001": {"name": "A Member"}}', encoding="utf-8")
        code = ("import sys, pathlib; from pipeline import privacy, redact, roster;"
                f"privacy.FORMS_PATH = pathlib.Path({str(forms)!r});"
                f"roster._CACHE = pathlib.Path({str(Path(directory) / 'roster.json')!r});"
                f"sys.exit(redact.main(['--check', '--no-cache', {str(payload)!r}]))")
        done = _production("-c", code, PRIVACY_TEST_SALT=_suite.SUITE_SALT)
    assert done.returncode == 1 and "1 occurrence(s)" in done.stdout, done.stdout + done.stderr[-500:]


def _production_files() -> list[Path]:
    found = [path for folder in ("pipeline", "scripts", ".github")
             for path in (ROOT / folder).rglob("*") if path.suffix in (".py", ".yml", ".sh")]
    assert len(found) > 100
    return found


def test_production_code_has_never_heard_of_the_mode():
    for path in _production_files():
        text = path.read_text(encoding="utf-8")
        assert _suite.SUITE_SALT not in text, path
        if path.name == "tests.yml":
            continue                    # it runs the suite, through the runner's flag
        assert _suite.HERMETIC_ENV not in text and "_suite" not in text.split(), path
        if path.is_relative_to(ROOT / "pipeline"):
            assert not re.search(r"(?m)^\s*(from|import) tests\b", text), path


def test_the_test_salt_is_read_in_one_place_and_set_by_no_workflow():
    readers = [path.relative_to(ROOT).as_posix() for path in _production_files()
               if "PRIVACY_TEST_SALT" in path.read_text(encoding="utf-8")]
    assert readers == ["pipeline/privacy.py"], readers


def test_no_production_caller_can_name_another_form_list():
    """The path is a constant of pipeline/privacy.py: no environment variable, no argument."""
    tree = ast.parse((ROOT / "pipeline" / "privacy.py").read_text(encoding="utf-8"))
    values = [ast.unparse(node.value) for node in ast.walk(tree) if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == "FORMS_PATH" for target in node.targets)]
    assert values == ["REFERENCE / 'privacy-forms.json'"], values
    names = {node.args[0].value for node in ast.walk(tree) if isinstance(node, ast.Call)
             and ast.unparse(node.func) in ("os.environ.get", "os.getenv")}
    assert {name for name in names if "PRIVACY" in name} == {"PRIVACY_SALT", "PRIVACY_TEST_SALT"}
    for path in _production_files():
        if path.suffix == ".py" and path.name != "privacy.py":
            text = path.read_text(encoding="utf-8")
            assert "forms_path=" not in text and not re.search(r"FORMS_PATH\s*=[^=]", text), path


def test_the_runner_will_not_mix_the_two_lists():
    runner = str(ROOT / "tests" / "run_tests.py")
    for flags, extra in ((["--hermetic"], {"PRIVACY_SALT": "anything"}),
                         (["--hermetic", "--salt-only"], {}), (["--salt-only"], {})):
        done = _production(runner, *flags, "test_normalize.py", **extra)
        assert done.returncode == 2, (flags, done.stdout[-300:])


def test_without_the_salt_or_the_flag_gate_tests_fail_rather_than_skip():
    done = _production(str(ROOT / "tests" / "run_tests.py"),
                       "test_privacy::test_token_run_matching_has_no_false_positives")
    assert done.returncode == 1 and "1 failed, 0 skipped" in done.stdout, done.stdout[-800:]
    assert "Use --hermetic" in done.stdout
