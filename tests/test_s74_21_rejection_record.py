"""S74-21 Package 2: what is kept of a rejected model text, and where.

The day record and the Actions log carry the names of the failing checks and the rejected text's
sha256, never the text or a span of it: the repository is public, so the log is a public surface,
and no location in CI is private end to end. Built on the test_voice fixtures (a stubbed model call).
"""
from __future__ import annotations

import contextlib
import io

from pipeline import distill, util
from tests.test_voice import _party_stmts, _swap, _tps

BAD = 'We said "a phrase no member ever wrote" across 9999 statements; the dominant message centers on it.'


def test_a_rejected_model_text_leaves_only_check_names_and_a_hash():
    restore = _swap(dry_run=lambda: False,
                    direct_call=lambda *a, **k: {"text": BAD, "tokens_in": 100, "tokens_out": 20})
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            out = distill.daily_line("D", "2026-07-13", _party_stmts(40), _tps(), None, {},
                                     allow_llm_voice=True)
    finally:
        restore()
    rej = out["rejection"]
    assert rej["model_text_sha256"] == util.sha256_hex(BAD)
    assert {"banned-style", "uncounted-number", "unbound-quote"} <= set(rej["model_text"])
    log = buf.getvalue()
    assert "Sonnet failed verify (checks" in log and util.sha256_hex(BAD)[:12] in log
    for fragment in ("a phrase no member ever wrote", "9999", "dominant message"):
        assert fragment not in log, fragment
        assert fragment not in repr(rej), fragment


def test_a_voice_error_is_logged_by_type_only():
    def boom(*a, **k):
        raise RuntimeError("upstream said: a phrase no member ever wrote")
    restore = _swap(dry_run=lambda: False, direct_call=boom)
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            out = distill.daily_line("D", "2026-07-13", _party_stmts(40), _tps(), None, {},
                                     allow_llm_voice=True)
    finally:
        restore()
    assert out["rejection"] == {"model_text": ["voice-error"]}
    assert "LLM voice failed (RuntimeError)" in buf.getvalue()
    assert "no member ever wrote" not in buf.getvalue()
