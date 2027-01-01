"""Every pipeline module can be the first one imported (2026-12-31).

pipeline.verify and pipeline.extract crashed when imported first, because verify reached earlier_use, build and
privacy, which reads verify. The suite missed it: by the time a test ran, another module had been imported.
$0, no network."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _modules():
    for path in sorted((ROOT / "pipeline").rglob("*.py")):
        parts = path.relative_to(ROOT).with_suffix("").parts
        yield ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _import_first(module):
    done = subprocess.run([sys.executable, "-c", f"import {module}"], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=120)
    return module, done.returncode, (done.stderr.strip().splitlines() or [""])[-1]


def test_every_pipeline_module_can_be_imported_first():
    modules = list(_modules())
    assert {"pipeline.verify", "pipeline.extract", "pipeline.site"} <= set(modules)
    with ThreadPoolExecutor(8) as pool:
        broken = [(m, why) for m, code, why in pool.map(_import_first, modules) if code]
    assert not broken, broken
