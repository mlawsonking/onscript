"""An upstream response smaller than the mirror never replaces the mirror.

The mirror exists so that one volunteer repository going away does not take the corpus with it. Each
pull rewrote the month file with whatever arrived, so an empty 200, an HTML error page or a
truncated file emptied the month, was counted as present, and was then uploaded over the only copy.
"""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from pipeline import fetch, util

REVISION = "a" * 40


def _body(count):
    return "".join(json.dumps({"url": f"https://x.house.gov/{i}", "text": "t"}) + "\n"
                   for i in range(count)).encode()


def _pull(held, body):
    """Return (rows, records in the mirror afterwards, pull stats) for a mirror holding `held`."""
    saved = fetch.MIRROR, util.http_get_metadata, fetch.source_revision
    with TemporaryDirectory() as td:
        fetch.MIRROR = Path(td)
        util.http_get_metadata = lambda *_a, **_k: (body, {})
        fetch.source_revision = lambda: REVISION
        try:
            if held:
                (fetch.MIRROR / "2025-01.jsonl").write_bytes(_body(held))
            rows, stats = fetch.pull_range("2025-01-01", "2025-01-31")
            return rows, len(fetch.load_mirror()), stats
        finally:
            fetch.MIRROR, util.http_get_metadata, fetch.source_revision = saved


def test_a_broken_response_never_empties_the_month():
    for body in (b"", b"<html>rate limited</html>", _body(1), _body(89)):
        rows, kept, stats = _pull(100, body)
        assert (rows, kept) == ([], 100), body[:20]
        assert stats["months_missing"] == 1      # which run_collect turns into an alert


def test_growth_and_a_small_upstream_deletion_are_accepted():
    for count in (100, 101, 500, 95):
        rows, kept, stats = _pull(100, _body(count))
        assert len(rows) == kept == count and stats["months_missing"] == 0


def test_a_month_the_mirror_does_not_hold_is_written_as_it_arrives():
    assert _pull(0, _body(3))[1] == 3
