"""Audit B: where the audit gets the essays it checks.

The essay gate (tests/test_s74_8_essay_gate.py) holds because exactly one function lists the
essays tree: pipeline.site.load_essays. A second reader would be a second, ungated publication
path, so the audit does not open the tree itself. It asks load_essays, with the gate day stated
as a parameter, and takes the figure folder from site.essay_figures_dir().

This is the only module under scripts/audit_b that imports from pipeline/. It shares no
measurement logic with the code that produced the essay figures: it only hands over the essay
text as the site would load it. The recompute scripts stay independent (corpus.py).

GATE_DAY is the audit's own date. An essay dated after it is not loaded, exactly as the public
site would not have loaded it that day, and so is not audited. Passing the day explicitly keeps
numbers.json from changing by itself on the morning a later essay comes due.

AUDITED_COMMIT pins the text the audit read. Two essays were corrected on 2026-12-30 because of
this audit, so the live files no longer hold the figures it checked. The audit report is history
dated 2026-12-22; its inputs are read from git as they stood, not from the corrected files. The
corrected figures are checked by scripts/corrections_2026_12/essays_check.py.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from pipeline import site  # noqa: E402

GATE_DAY = "2026-12-22"
AUDITED_COMMIT = "e2f6dd9ea"            # the last commit to touch the essays before the audit
_LIVE_TREE = site.essay_figures_dir().parent


@lru_cache(maxsize=1)
def _audited_tree() -> Path:
    """The essays tree as it stood at AUDITED_COMMIT, written to a temporary directory."""
    base = _LIVE_TREE.relative_to(REPO).as_posix()

    def git(*args: str) -> bytes:
        return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, check=True).stdout

    _audited_tree.keep = tempfile.TemporaryDirectory(prefix="audit-b-essays-")
    out = Path(_audited_tree.keep.name)
    for name in git("ls-tree", "-r", "--name-only", AUDITED_COMMIT, base + "/").decode().splitlines():
        target = out / Path(name).relative_to(base)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git("show", f"{AUDITED_COMMIT}:{name}"))
    return out


def essays(gate_day: str = GATE_DAY) -> list[tuple[str, dict]]:
    """(slug, essay) for every essay due on gate_day, in slug order.

    load_essays adds a "slug" key when the file has none; no committed essay authors one, and the
    slug is the file name, an identifier and not printed prose, so it is left out of the returned
    essay to keep the audited fields the authored ones."""
    out = []
    for essay in site.load_essays(_audited_tree(), product_day=gate_day):
        slug = str(essay["slug"])
        out.append((slug, {k: v for k, v in essay.items() if k != "slug"}))
    return sorted(out, key=lambda pair: pair[0])


def figures_dir() -> Path:
    return _audited_tree() / "figures"


def tree_label() -> str:
    """The essays tree as a repo-relative path, for report text. Derived from the owner."""
    return _LIVE_TREE.relative_to(REPO).as_posix()
