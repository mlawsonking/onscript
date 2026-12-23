"""The test suite's one command. No pytest needed (pytest also discovers these files).

  python tests/run_tests.py --hermetic     # no secret needed: this is what a pull request runs
  python tests/run_tests.py                # the real privacy gate; needs PRIVACY_SALT
  python tests/run_tests.py --salt-only    # only the tests that need the real salt
  python tests/run_tests.py --hermetic test_normalize.py test_privacy::test_fold_typography_is_required

Every file runs in its own process, four at a time, so a test cannot pass because an earlier file
left state behind. Exit code 0 means every selected test passed or is a listed skip. A failed test,
a file that will not import, a file with no tests, a process that dies or runs out of time, a write
into the checkout, a network call, an unlisted skip, and an empty selection all exit 1.

ONSCRIPT_TEST_HERMETIC=1 is the same as --hermetic. tests/_suite.py explains the mode and lists the
tests it skips.
"""
from __future__ import annotations

import argparse
import importlib.util
import inspect
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import _suite  # noqa: E402

JOBS = 4
# Seconds one file may take. The slowest took 17 s on 2026-12-22, so this is a hang, not a slow file.
FILE_TIMEOUT = 240


# --- one file, in its own process ------------------------------------------------------------------
def _outcome(fn) -> tuple[str, str]:
    try:
        value = fn()
    except unittest.SkipTest as skip:
        return "skip", str(skip)
    except KeyboardInterrupt:
        raise
    except BaseException:  # noqa: BLE001 - SystemExit inside a test is a failure, not an exit
        return "fail", traceback.format_exc()
    if inspect.isawaitable(value) or inspect.isgenerator(value):
        return "fail", "the test returned a coroutine or generator, so its body never ran"
    return "pass", ""


def run_file(job: dict) -> int:
    path = Path(job["file"])
    with open(job["results"], "a", encoding="utf-8") as sink:
        def record(**row):
            sink.write(json.dumps(row) + "\n")
            sink.flush()

        try:
            _suite.arm(job["forms"], job["roster"])
            _suite.guard_process()
            spec = importlib.util.spec_from_file_location(path.stem, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)  # type: ignore[union-attr]
        except BaseException:  # noqa: BLE001 - the parent has to hear about it
            record(event="error", detail="the file could not be imported\n" + traceback.format_exc())
            return 0
        names = [name for name in dir(module)
                 if name.startswith("test_") and callable(getattr(module, name))]
        missing = sorted(set(job["only"] or ()) - set(names))
        stale = sorted(test for test in _suite.SKIPS
                       if test.split("::")[0] == path.stem and test.split("::")[1] not in names)
        for name in missing:
            record(event="error", detail=f"no such test: {path.stem}::{name}")
        for test in stale:
            record(event="error", detail=f"tests/_suite.py lists a skip for a test that is gone: {test}")
        for name in names:
            if job["only"] and name not in job["only"]:
                continue
            test = f"{path.stem}::{name}"
            need, why = _suite.SKIPS.get(test, (None, ""))
            if need == _suite.NEEDS_SALT and job["hermetic"]:
                record(event="result", name=name, status="skip", detail=f"needs the real salt: {why}")
                continue
            record(event="start", name=name)
            status, detail = _outcome(getattr(module, name))
            if status == "skip" and need is None:
                status, detail = "fail", f"skipped without being listed in tests/_suite.py: {detail}"
            record(event="result", name=name, status=status, detail=detail)
        for violation in sorted(set(_suite.VIOLATIONS)):
            record(event="error", detail=violation)
        record(event="done")
    return 0


# --- the run -----------------------------------------------------------------------------------------
def _stop(process: subprocess.Popen) -> None:
    """End the file's process and everything it started."""
    if os.name == "posix":
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    else:
        process.kill()
    process.wait()


def launch(job: dict, env: dict, timeout: float) -> dict:
    """Run one file and read back what it recorded. The file's own output is never parsed."""
    started = time.monotonic()
    results, output = Path(job["results"]), Path(job["output"])
    results.touch()
    timed_out = False
    with output.open("wb") as sink:
        process = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "--one-file", json.dumps(job)],
            cwd=HERE.parent, env=env, stdin=subprocess.DEVNULL, stdout=sink, stderr=subprocess.STDOUT,
            start_new_session=os.name == "posix")
        try:
            process.wait(timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            _stop(process)
    rows = [json.loads(line) for line in results.read_text(encoding="utf-8").splitlines()]
    tests = [row for row in rows if row["event"] == "result"]
    errors = [row["detail"] for row in rows if row["event"] == "error"]
    if not any(row["event"] == "done" for row in rows) and not errors:
        started_names = [row["name"] for row in rows if row["event"] == "start"]
        finished = {row["name"] for row in tests}
        running = next((name for name in reversed(started_names) if name not in finished), None)
        where = f" in {running}" if running else ""
        errors.append(f"no result after {timeout:g} s{where}; the file was stopped" if timed_out
                      else f"the process ended early{where} with exit code {process.returncode}")
    if not tests and not errors:
        errors.append("the file has no tests")
    return {"stem": Path(job["file"]).stem, "tests": tests, "errors": errors,
            "seconds": time.monotonic() - started,
            "output": output.read_text(encoding="utf-8", errors="replace")}


def select(names: list[str]) -> dict[Path, set[str] | None]:
    """{file: the test names asked for, or None for all of them}."""
    if not names:
        return {path: None for path in sorted(HERE.glob("test_*.py"))}
    chosen: dict[Path, set[str] | None] = {}
    for name in names:
        file, _, test = name.partition("::")
        path = Path(file if file.endswith(".py") else file + ".py")
        path = path if path.is_file() else HERE / path.name
        if not path.is_file():
            raise SystemExit(f"no such test file: {file}")
        path = path.resolve()
        if not test:
            chosen[path] = None
        elif chosen.get(path, set()) is not None:
            chosen.setdefault(path, set()).add(test)   # type: ignore[union-attr]
    return chosen


def _show(result: dict) -> None:
    counts = {status: sum(row["status"] == status for row in result["tests"])
              for status in ("pass", "fail", "skip")}
    bad = counts["fail"] or result["errors"]
    print(f"{'FAIL' if bad else 'ok  '} {result['stem']}: {counts['pass']} passed, "
          f"{counts['fail']} failed, {counts['skip']} skipped ({result['seconds']:.1f}s)", flush=True)


def _summary(chosen, results: list[dict], mode: str, seconds: float) -> tuple[list[str], int]:
    rows = [(result["stem"], row) for result in results for row in result["tests"]]
    passed = sum(row["status"] == "pass" for _, row in rows)
    skipped = [(stem, row) for stem, row in rows if row["status"] == "skip"]
    failed = [(stem, row) for stem, row in rows if row["status"] == "fail"]
    errors = [(result["stem"], error) for result in results for error in result["errors"]]
    lines = [f"{passed} passed, {len(failed)} failed, {len(skipped)} skipped, {len(errors)} file "
             f"errors in {len(chosen)} files, {seconds:.0f}s ({mode})"]
    lines += [f"  SKIP {stem}::{row['name']}: {row['detail']}" for stem, row in skipped]
    lines += [f"  FAIL {stem}::{row['name']}" for stem, row in failed]
    lines += [f"  ERROR {stem}: {error.strip().splitlines()[0]}" for stem, error in errors]
    ran = passed + len(failed)
    if not ran:
        lines.append("  ERROR no test ran, and a suite that ran nothing has proved nothing")
    return lines, 1 if failed or errors or not ran else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tests", nargs="*", help="test files, or file::test names; default all")
    parser.add_argument("--hermetic", action="store_true",
                        default=os.environ.get(_suite.HERMETIC_ENV) == "1",
                        help="use a synthetic privacy list; needs no secret")
    parser.add_argument("--salt-only", action="store_true",
                        help="only the tests that need the real PRIVACY_SALT")
    parser.add_argument("--jobs", type=int, default=JOBS)
    parser.add_argument("--timeout", type=float, default=FILE_TIMEOUT, help="seconds per file")
    parser.add_argument("--one-file", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.one_file:
        return run_file(json.loads(args.one_file))

    salted = bool(os.environ.get("PRIVACY_SALT", "").strip())
    if args.hermetic and (salted or args.salt_only):
        # Two answers to "which list is this judged against" is how a synthetic pass gets read as a
        # real one.
        parser.error("--hermetic is for a run without PRIVACY_SALT, and excludes --salt-only")
    if args.salt_only and (not salted or args.tests):
        parser.error("--salt-only takes no test names and needs PRIVACY_SALT")
    unsalted_note = ("PRIVACY_SALT is not set, so tests that touch the privacy gate fail. "
                     "Use --hermetic to run without it.")
    if not salted and not args.hermetic:
        print(unsalted_note, flush=True)

    mode = "hermetic: synthetic privacy list" if args.hermetic else (
        "real privacy list" if salted else "no privacy salt")
    chosen = select(_suite.salted_ids() if args.salt_only else args.tests)
    began = time.monotonic()
    before = _suite.tree_state()
    with tempfile.TemporaryDirectory(prefix="onscript-suite-", ignore_cleanup_errors=True) as name:
        scratch = Path(name)
        forms = str(_suite.write_form_list(scratch)) if args.hermetic else None
        # A restored roster is used when the real gate is; hermetic runs always use the committed one.
        roster = None if _suite.roster_restored() and not args.hermetic else str(
            _suite.write_roster(scratch))
        print(f"{len(chosen)} files, {args.jobs} at a time ({mode}; roster "
              f"{'from the committed term data' if roster else 'as restored'})", flush=True)

        def one(item: tuple[int, tuple[Path, set[str] | None]]) -> dict:
            number, (path, only) = item
            home = scratch / f"{number:03d}"
            home.mkdir()
            job = {"file": str(path), "only": sorted(only) if only else None,
                   "hermetic": args.hermetic, "forms": forms, "roster": roster,
                   "results": str(scratch / f"{number:03d}.jsonl"),
                   "output": str(scratch / f"{number:03d}.log")}
            result = launch(job, _suite.child_env(dict(os.environ), hermetic=args.hermetic,
                                                  scratch=home), args.timeout)
            _show(result)
            return result

        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            results = list(pool.map(one, enumerate(chosen.items())))

    left = sorted(_suite.tree_state() - before)
    if left:
        # The guard inside each process cannot see the processes a test starts. This can.
        results.append({"stem": "checkout", "tests": [], "seconds": 0.0, "output": "",
                        "errors": [f"the run left files behind or changed them: {', '.join(left)}"]})
    for result in results:
        details = [f"--- {result['stem']}::{row['name']} ---\n{row['detail']}"
                   for row in result["tests"] if row["status"] == "fail"]
        details += [f"--- {result['stem']} ---\n{error}" for error in result["errors"]]
        if details:
            print("\n" + "\n".join(details))
            if result["output"].strip():
                print(f"--- {result['stem']}: last output ---\n{result['output'][-3000:]}")
    lines, code = _summary(chosen, results, mode, time.monotonic() - began)
    print("\n" + "\n".join(lines))
    if code and not salted and not args.hermetic:
        print(unsalted_note)
    page = os.environ.get("GITHUB_STEP_SUMMARY")
    if page:
        with open(page, "a", encoding="utf-8") as sink:
            sink.write("### Tests\n\n```\n" + "\n".join(lines) + "\n```\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
