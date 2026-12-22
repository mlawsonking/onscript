"""The privacy salt is CI-only (2026-12-21): no on-disk salt file, and admission that needs no salt
runs anywhere.

The salt lives only in the PRIVACY_SALT GitHub Actions secret. These tests pin three things:
  * a readable file named by PRIVACY_SALT_FILE is NOT a salt any more (fail-closed, no fallback);
  * `scripts/privacy_add.py --check` runs gates (0)(a)(b) with no salt in the environment;
  * `--forms-env` (the privacy-admit workflow's path) writes a hash and never prints a form.
Every form here is synthetic nonsense; no real name appears. Each test runs in a SUBPROCESS with a
scrubbed environment and temporary copies of the list files, so the committed
data/reference/privacy-forms.json is never written and this process's gate state is untouched.
"""
import hashlib
import hmac
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable

TEST_SALT = "synthetic-test-salt-not-a-secret-0001"
FORMS = ["zzqx vvpl", "qqjw kkzr wwxt"]          # synthetic, multi-token, collide with nothing
FORM_TOKENS = {t for f in FORMS for t in f.split()}
COMMITTED = ROOT / "data" / "reference" / "privacy-forms.json"


def _scrubbed_env(**extra) -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in ("PRIVACY_SALT", "PRIVACY_TEST_SALT", "PRIVACY_SALT_FILE",
                        "PRIVACY_ADD_FORMS")}
    env.update(extra)
    return env


def _mac(s: str) -> str:
    return hmac.new(TEST_SALT.encode(), s.encode(), hashlib.sha256).hexdigest()


# Runs privacy_add.main() against temp list copies and a synthetic roster (data/reference/roster.json
# is runtime state, absent on a fresh checkout), with argv passed in as JSON.
_DRIVER = r"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / "scripts"))
from pipeline import privacy, roster
forms_path, allow_path, argv = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
privacy.FORMS_PATH = Path(forms_path)
privacy.ALLOWLIST_PATH = Path(allow_path)
roster.load = lambda *a, **k: {"Z000001": {"name": "Qqzv Synthetic Member"}}
import privacy_add
raise SystemExit(privacy_add.main(argv))
"""


def _run_add(tmp: Path, argv: list, env: dict) -> tuple[subprocess.CompletedProcess, dict]:
    fp, ap = tmp / "forms.json", tmp / "allow.json"
    fp.write_text(json.dumps({
        "version": 1, "max_form_tokens": 3, "canary": _mac("onscript-privacy-canary-v1"),
        "forms": [], "entries": [],
    }), encoding="utf-8")
    ap.write_text(json.dumps({"allow": ["public budget policy"]}), encoding="utf-8")
    result = subprocess.run([PY, "-c", _DRIVER, str(fp), str(ap), json.dumps(argv)], cwd=ROOT,
                            env=env, capture_output=True, text=True, timeout=120)
    return result, json.loads(fp.read_text(encoding="utf-8"))


def test_a_readable_privacy_salt_file_is_not_a_salt():
    with tempfile.TemporaryDirectory() as d:
        salt_file = Path(d) / "privacy-salt.txt"
        salt_file.write_text("synthetic-salt-on-disk-must-be-ignored\n", encoding="utf-8")
        code = ("from pipeline import privacy\n"
                "try:\n"
                "    privacy._read_salt()\n"
                "except privacy.PrivacyGateError as e:\n"
                "    print('REFUSED:', e)\n"
                "else:\n"
                "    print('SALT WAS READ')\n")
        result = subprocess.run([PY, "-c", code], cwd=ROOT,
                                env=_scrubbed_env(PRIVACY_SALT_FILE=str(salt_file)),
                                capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr[-500:]
    assert "SALT WAS READ" not in result.stdout, "a salt file was used: the file fallback is back"
    assert "REFUSED:" in result.stdout and "PRIVACY_SALT" in result.stdout, result.stdout


def test_check_runs_the_gates_with_no_salt_in_the_environment():
    committed_before = COMMITTED.read_bytes()
    with tempfile.TemporaryDirectory() as d:
        result, doc = _run_add(Path(d), ["--check", "zzqx synthetic placeholder"], _scrubbed_env())
    assert result.returncode == 0, result.stdout + result.stderr[-800:]
    assert "passed gates (0)(a)(b)" in result.stdout, result.stdout
    assert "happen in CI" in result.stdout, result.stdout
    assert doc["forms"] == [], "--check wrote a hash"
    assert COMMITTED.read_bytes() == committed_before


def test_check_still_rejects_a_single_token_form_without_the_salt():
    with tempfile.TemporaryDirectory() as d:
        result, _ = _run_add(Path(d), ["--check", "zzqx"], _scrubbed_env())
    assert result.returncode == 1 and "single-token" in result.stdout, result.stdout


def test_the_write_path_without_a_salt_fails_closed():
    with tempfile.TemporaryDirectory() as d:
        result, doc = _run_add(Path(d), ["zzqx vvpl"], _scrubbed_env())
    assert result.returncode != 0
    assert "PRIVACY_SALT" in result.stderr, result.stderr[-500:]
    assert doc["forms"] == []


def test_forms_env_writes_hashes_and_never_prints_a_form():
    committed_before = COMMITTED.read_bytes()
    env = _scrubbed_env(PRIVACY_TEST_SALT=TEST_SALT, SYNTH_FORMS="\n".join(FORMS) + "\n")
    with tempfile.TemporaryDirectory() as d:
        result, doc = _run_add(Path(d), ["--forms-env", "SYNTH_FORMS", "--reason", "test"], env)
    assert result.returncode == 0, result.stdout + result.stderr[-800:]
    assert sorted(doc["forms"]) == sorted(_mac(f) for f in FORMS)
    assert doc["canary"] == _mac("onscript-privacy-canary-v1")
    printed = (result.stdout + result.stderr).lower()
    leaked = sorted(t for t in FORM_TOKENS if t in printed)
    assert not leaked, f"--forms-env printed form tokens: {leaked}"
    assert "form #1" in result.stdout and "form #2" in result.stdout, result.stdout
    assert COMMITTED.read_bytes() == committed_before


def test_forms_env_rejection_messages_do_not_echo_the_form():
    """A roster collision must not name the member either: the member's name contains the form."""
    env = _scrubbed_env(PRIVACY_TEST_SALT=TEST_SALT, SYNTH_FORMS="qqzv synthetic\n")
    with tempfile.TemporaryDirectory() as d:
        result, doc = _run_add(Path(d), ["--forms-env", "SYNTH_FORMS"], env)
    assert result.returncode == 1 and "REJECTED" in result.stdout, result.stdout
    printed = (result.stdout + result.stderr).lower()
    assert "qqzv" not in printed and "z000001" not in printed, printed
    assert doc["forms"] == []


def test_forms_env_and_positional_forms_are_mutually_exclusive():
    env = _scrubbed_env(SYNTH_FORMS="zzqx vvpl\n")
    with tempfile.TemporaryDirectory() as d:
        result, _ = _run_add(Path(d), ["--check", "--forms-env", "SYNTH_FORMS", "qqjw kkzr"], env)
    assert result.returncode == 2 and "mutually exclusive" in result.stderr, result.stderr[-500:]
