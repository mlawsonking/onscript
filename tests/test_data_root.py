"""The onscript-data root resolves through ONE setting (2026-12-21, after the X: drive failed).

`pipeline.dataroot.DATA_ROOT` reads `ONSCRIPT_DATA_ROOT` and defaults to `H:\\onscript-data`. A
hardcoded drive letter in code is how a dead disk becomes a dozen broken scripts, so no tracked
code under pipeline/, scripts/ or .github/ may construct a Path on the old X: volume. The
environment checks run in SUBPROCESSES so this process's own import of the module is irrelevant.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable

_OLD_VOLUME_PATH = re.compile(r'Path\(\s*r?["\']X:', re.IGNORECASE)


def _tracked(*prefixes: str) -> list[str]:
    out = subprocess.run(["git", "ls-files", "--", *prefixes], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    return [p for p in out.splitlines() if p.endswith((".py", ".yml", ".yaml", ".ps1", ".bat"))]


def _data_root_in(env: dict) -> str:
    result = subprocess.run(
        [PY, "-c", "from pipeline.dataroot import DATA_ROOT; print(DATA_ROOT)"],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr[-500:]
    return result.stdout.strip()


def test_no_tracked_code_constructs_a_path_on_the_old_x_volume():
    files = _tracked("pipeline/", "scripts/", ".github/")
    assert len(files) > 50, f"git ls-files found too little to be a real scan: {len(files)}"
    offenders = []
    for rel in files:
        text = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
        for n, line in enumerate(text.splitlines(), 1):
            if _OLD_VOLUME_PATH.search(line):
                offenders.append(f"{rel}:{n}: {line.strip()}")
    assert not offenders, ("hardcoded X: paths; use pipeline.dataroot.DATA_ROOT:\n"
                           + "\n".join(offenders))


def test_the_pattern_catches_the_shapes_it_exists_for():
    for case in ('RAW = Path("X:/onscript-data/elections/raw")',
                 'P = Path(r"X:\\onscript-data\\reference")'):
        assert _OLD_VOLUME_PATH.search(case), case
    assert not _OLD_VOLUME_PATH.search('EVID = DATA_ROOT / "elections" / "derived"')


def test_data_root_honours_the_environment_variable():
    env = dict(os.environ)
    env["ONSCRIPT_DATA_ROOT"] = str(ROOT / "tests" / "_synthetic_data_root")
    assert _data_root_in(env) == str(ROOT / "tests" / "_synthetic_data_root")


def test_data_root_defaults_to_the_pooled_volume():
    env = {k: v for k, v in os.environ.items() if k != "ONSCRIPT_DATA_ROOT"}
    assert _data_root_in(env) == r"H:\onscript-data"


def test_an_empty_variable_falls_back_to_the_default():
    env = dict(os.environ)
    env["ONSCRIPT_DATA_ROOT"] = ""
    assert _data_root_in(env).endswith("onscript-data")
    assert _data_root_in(env).startswith("H:")


def test_importing_the_module_touches_no_disk():
    """A nonexistent root must import cleanly: the module is a pure path, never a probe."""
    env = dict(os.environ)
    env["ONSCRIPT_DATA_ROOT"] = str(ROOT / "tests" / "_no_such_data_root")
    assert _data_root_in(env).endswith("_no_such_data_root")
    assert not (ROOT / "tests" / "_no_such_data_root").exists()
