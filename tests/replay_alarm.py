"""Run a script of scripts/alarm/ on the suite's synthetic privacy list, for machines without the real salt.

  python tests/replay_alarm.py extract RAW OUT scraped 2023-01 2023-02
  python tests/replay_alarm.py score DATA RAW scraped test

The synthetic list cannot know the admitted names, so what these runs write stays out of the repository.
"""
from __future__ import annotations

import os
import runpy
import sys
import tempfile
from pathlib import Path

import _suite

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts" / "alarm"


def main() -> None:
    name = sys.argv[1]
    if os.environ.get("PRIVACY_SALT"):
        raise SystemExit("PRIVACY_SALT is set: run the script itself")
    os.environ["PRIVACY_TEST_SALT"] = _suite.SUITE_SALT
    sys.path[:0] = [str(SCRIPTS.parents[1]), str(SCRIPTS)]
    with tempfile.TemporaryDirectory() as scratch:
        from pipeline import privacy
        privacy.FORMS_PATH = _suite.write_form_list(Path(scratch))
        sys.argv = [str(SCRIPTS / f"{name}.py"), *sys.argv[2:]]
        runpy.run_path(sys.argv[0], run_name="__main__")


if __name__ == "__main__":
    main()
