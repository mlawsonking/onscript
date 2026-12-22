"""What the project says about its public data is what the data and the commands do.

Until 2026-12-22 the README said the public data was "sufficient to reproduce the measurement without
those secrets", and the methodology called the release "immutable, date-stamped". The rebuild stops
without PRIVACY_SALT, and data-latest is one release that every run overwrites. These tests run the
documented commands without the salt and hold every surface to the result (Constitution Article XVII).
"""
from __future__ import annotations

import html as html_lib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from pipeline import config, public_strings, site

ROOT = Path(__file__).resolve().parent.parent
SURFACES = {
    "README.md": (ROOT / "README.md").read_text(encoding="utf-8"),
    "SECURITY.md": (ROOT / "SECURITY.md").read_text(encoding="utf-8"),
    "CITATION.cff": (ROOT / "CITATION.cff").read_text(encoding="utf-8"),
    "docs/32": (ROOT / "docs" / "32-RELEASE-PROVENANCE.md").read_text(encoding="utf-8"),
}


def _text(html: str) -> str:
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", html)))


def _surfaces() -> dict:
    pages = {"methodology": _text(site.methodology_body()), "about": _text(site.about_body())}
    return {name: re.sub(r"\s+", " ", text) for name, text in {**SURFACES, **pages}.items()}


def _without_salt(*argv: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("PRIVACY_")}
    return subprocess.run([sys.executable, "-B", *argv], cwd=ROOT, env=env, capture_output=True,
                          text=True, encoding="utf-8", timeout=300)


def test_the_commands_said_to_need_no_secret_run_without_one():
    with tempfile.TemporaryDirectory() as td:
        asset = Path(td) / "state.tar.gz"
        asset.write_bytes(b"asset")
        wrote = _without_salt("-m", "pipeline.release_provenance", "write", str(asset))
        assert wrote.returncode == 0, wrote.stderr
        verified = _without_salt("-m", "pipeline.release_provenance", "verify", str(asset))
        assert verified.returncode == 0, verified.stderr
    subset = _without_salt("scripts/reproduce_subset.py")
    assert subset.returncode == 0 and json.loads(subset.stdout)["byte_identical"] is True
    assert _without_salt("-m", "pipeline.archive_restore", "--help").returncode == 0


def test_the_commands_said_to_need_the_salt_stop_without_it():
    checked = _without_salt("-m", "pipeline.redact", "--check", "data/reference/corrections-count.json")
    assert checked.returncode != 0 and "PRIVACY_SALT is not set" in checked.stderr
    # The rebuild's first gated step, on one statement: rebuild.py itself needs the raw asset.
    code = ("from pipeline import phrases; phrases.PhraseEngine().build([{'id': 'x', 'lane': 1, "
            "'published_at': '2026-12-18', 'text': 'We will lower costs for working families today.', "
            "'member': {'bioguide': 'A000000', 'party': 'D', 'state': 'CA'}}])")
    engine = _without_salt("-c", code)
    assert engine.returncode != 0 and "PRIVACY_SALT is not set" in engine.stderr, engine.stderr[-400:]


def test_no_surface_calls_the_release_immutable_dated_or_enough_for_the_rebuild():
    false = re.compile(r"immutable, date|date-stamped release|stored immutably|immutable (?:data release|"
                       r"records|source mirror)|dated release assets|pristine|sufficient to reproduce|"
                       r"rebuilt independently|rebuildable from source|Wayback Machine capture\.", re.I)
    for name, text in _surfaces().items():
        assert not false.search(text), (name, false.search(text).group(0))
    for name in ("README.md", "SECURITY.md", "docs/32", "methodology"):
        assert "one rolling release" in _surfaces()[name], name
    for name in ("README.md", "docs/32"):
        assert "PRIVACY_SALT" in _surfaces()[name], name
    for name in ("methodology", "about"):
        assert public_strings.WITHOUT_SALT_NOTE in _surfaces()[name], name


def test_each_run_records_the_upstream_commit_and_the_hash_of_every_month_file():
    manifests = [json.loads(p.read_text(encoding="utf-8")) for p in
                 sorted((config.DERIVED / "manifest").glob("collect-2*.json"))[-30:]]
    assert len(manifests) == 30
    for manifest in manifests:
        upstream = manifest["upstream_provenance"]
        assert re.fullmatch(r"[0-9a-f]{40}", upstream["upstream_commit"]), manifest["run_id"]
        assert upstream["files"] and all(re.fullmatch(r"[0-9a-f]{64}", row["content_sha256"])
                                         for row in upstream["files"]), manifest["run_id"]
    # The files do change between runs, which is why no surface may call them immutable.
    first, last = ({row["path"]: row["content_sha256"] for row in m["upstream_provenance"]["files"]}
                   for m in (manifests[0], manifests[-1]))
    assert any(first[path] != last[path] for path in first if path in last)


def test_the_corrections_page_gives_the_address_the_about_page_gives():
    page = site.corrections_index_body([])
    assert "being established" not in page
    assert f"mailto:{config.CONTACT_EMAIL}" in page and f"mailto:{config.CONTACT_EMAIL}" in site.about_body()
