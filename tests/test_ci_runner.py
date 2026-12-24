"""The runner goes red on everything that should turn it red.

A test runner that passes is trusted, so each way it could report a false pass is driven here for
real: a throwaway test file, the actual command, and its exit code.
"""
from __future__ import annotations

import ast
import collections
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import _suite

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "tests" / "run_tests.py"


def _run(files: dict[str, str], *flags: str, env: dict | None = None, names=()) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as directory:
        paths = []
        for name, body in files.items():
            path = Path(directory) / name
            path.write_text(body, encoding="utf-8")
            paths.append(str(path))
        clean = {key: value for key, value in os.environ.items()
                 if not key.startswith("PRIVACY_") and key != "GITHUB_STEP_SUMMARY"}
        done = subprocess.run([sys.executable, str(RUNNER), *(flags or ("--hermetic",)), *paths, *names],
                              cwd=ROOT, env={**clean, **(env or {})}, capture_output=True, text=True,
                              timeout=120)
    return done.returncode, done.stdout + done.stderr


GOOD = "def test_fine():\n    assert 1 + 1 == 2\n"


def test_a_passing_file_is_green_and_counted():
    code, out = _run({"test_good.py": GOOD})
    assert code == 0, out
    assert "1 passed, 0 failed, 0 skipped, 0 file errors in 1 files" in out, out


def test_a_failing_assertion_is_red_and_named():
    code, out = _run({"test_good.py": GOOD, "test_bad.py": "def test_wrong():\n    assert 1 == 2\n"})
    assert code == 1, out
    assert "FAIL test_bad::test_wrong" in out and "1 passed, 1 failed" in out, out


def test_a_file_that_will_not_import_is_red_and_the_others_still_run():
    code, out = _run({"test_good.py": GOOD, "test_broken.py": "import no_such_module_anywhere\n" + GOOD})
    assert code == 1, out
    assert "ERROR test_broken: the file could not be imported" in out and "1 passed" in out, out


def test_a_file_without_tests_is_red():
    code, out = _run({"test_good.py": GOOD, "test_empty.py": "VALUE = 1\n"})
    assert code == 1 and "ERROR test_empty: the file has no tests" in out, out


def test_a_process_that_ends_early_with_exit_code_zero_is_red():
    code, out = _run({"test_exit.py": "import os\ndef test_leaves():\n    os._exit(0)\n"})
    assert code == 1 and "ended early in test_leaves with exit code 0" in out, out


def test_system_exit_inside_a_test_is_a_failure_and_not_an_exit():
    code, out = _run({"test_exit.py": "def test_a():\n    raise SystemExit(0)\n" + GOOD})
    assert code == 1 and "1 passed, 1 failed" in out, out


def test_a_file_that_hangs_is_stopped_and_red():
    code, out = _run({"test_slow.py": "import time\ndef test_hangs():\n    time.sleep(60)\n"},
                     "--hermetic", "--timeout", "3")
    assert code == 1 and "no result after 3 s in test_hangs" in out, out


def test_a_test_whose_body_never_ran_is_red():
    code, out = _run({"test_lazy.py": "async def test_a():\n    assert False\n"
                                      "def test_b():\n    assert False\n    yield\n"})
    assert code == 1 and "0 passed, 2 failed" in out, out


def test_a_skip_nobody_listed_is_a_failure():
    code, out = _run({"test_quiet.py": "import unittest\ndef test_a():\n"
                                       "    raise unittest.SkipTest('not today')\n"})
    assert code == 1 and "skipped without being listed" in out, out


def test_a_name_that_matches_no_test_is_red():
    code, out = _run({}, "--hermetic", names=["test_pipeline::test_no_such_thing"])
    assert code == 1 and "no such test: test_pipeline::test_no_such_thing" in out, out


def test_one_file_cannot_see_the_state_another_left_behind():
    leaves = "from pipeline import config\ndef test_a():\n    config.LEFT_BEHIND = True\n"
    looks = "from pipeline import config\ndef test_b():\n    assert not hasattr(config, 'LEFT_BEHIND')\n"
    code, out = _run({"test_a_first.py": leaves, "test_b_second.py": looks}, "--hermetic", "--jobs", "1")
    assert code == 0, out


def test_a_write_into_the_checkout_is_red():
    target = ROOT / "tests" / "written_by_a_test.txt"
    try:
        code, out = _run({"test_writes.py": f"def test_a():\n    open({str(target)!r}, 'w').close()\n"})
    finally:
        # Through a child, so that this test's own guard sees no write.
        subprocess.run([sys.executable, "-c", "import pathlib,sys;pathlib.Path(sys.argv[1]).unlink(True)",
                        str(target)], check=True)
    assert code == 1 and "wrote into the checkout" in out and "left files behind" in out, out


def test_a_network_call_is_refused_and_red_even_when_the_test_swallows_it():
    body = ("import urllib.request\ndef test_a():\n    try:\n"
            "        urllib.request.urlopen('http://example.invalid/', timeout=1)\n"
            "    except Exception:\n        pass\n")
    code, out = _run({"test_online.py": body}, env={"http_proxy": "", "HTTP_PROXY": ""})
    assert code == 1 and "tried to reach the network" in out, out


def test_no_test_process_sees_a_credential():
    """The paging, posting and paid-model code all read these names."""
    held = {"NTFY_TOPIC": "x", "ANTHROPIC_API_KEY": "x", "BSKY_BLUE_APP_PASSWORD": "x", "GH_TOKEN": "x",
            "GITHUB_TOKEN": "x", "GITHUB_ACTIONS": "true", "POSTING_ENABLED": "true", "PRIVACY_SALT": "x"}
    hermetic = _suite.child_env({**held, "PATH": "p"}, hermetic=True, scratch=ROOT)
    assert not set(held) & set(hermetic) and hermetic["PATH"] == "p"
    assert hermetic["PRIVACY_TEST_SALT"] == _suite.SUITE_SALT
    salted = _suite.child_env({**held, "PRIVACY_TEST_SALT": "y"}, hermetic=False, scratch=ROOT)
    assert salted["PRIVACY_SALT"] == "x" and "PRIVACY_TEST_SALT" not in salted
    assert set(held) & set(salted) == {"PRIVACY_SALT"}


def test_no_file_defines_the_same_test_twice():
    """The second definition replaces the first, which then never runs and is never counted."""
    lost = []
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = collections.Counter(node.name for node in tree.body
                                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)))
        lost += [f"{path.name}: {name}" for name, count in names.items()
                 if count > 1 and name.startswith("test_")]
    assert not lost, lost


def test_the_skip_list_is_this_long_and_no_longer():
    """Every entry is a claim no pull request checks. Raise the number only in review."""
    needs = collections.Counter(need for need, _why in _suite.SKIPS.values())
    assert needs == {_suite.NEEDS_SALT: 4, _suite.NEEDS_DATA: 2, _suite.NEEDS_WINDOWS: 1}
    for test in [*_suite.SKIPS, *_suite.SALTED_TOO]:
        stem, name = test.split("::")
        assert f"def {name}(" in (ROOT / "tests" / f"{stem}.py").read_text(encoding="utf-8"), test
