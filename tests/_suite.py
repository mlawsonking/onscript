"""What the test runner knows that a test file does not: the hermetic privacy list, the member
roster, the tests that cannot run without the real salt, and the guards around every test process.

WHY THIS EXISTS. PRIVACY_SALT is held only as a GitHub Actions secret, so no pull request and no
developer machine can load the committed privacy list. Without a second mode the suite could not run
in full anywhere outside a trusted job on the default branch.

WHAT HERMETIC MODE IS. The runner writes a SYNTHETIC form list, keyed by a public test salt, into a
temporary directory and points this process's `privacy.FORMS_PATH` at it before any test file loads.
Nothing under pipeline/ or scripts/ knows the mode exists. The production gate still refuses without
PRIVACY_SALT, and it still refuses the test salt against the committed list, because the committed
canary was not made with it. tests/test_ci_hermetic_gate.py proves both on the real entry points.

A test whose claim is about the REAL list would pass vacuously against synthetic forms, so it is
skipped, counted and named in SKIPS below. It runs with the real salt on every push to main
(.github/workflows/tests.yml). A skip that is not listed here is a failure.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

HERMETIC_ENV = "ONSCRIPT_TEST_HERMETIC"

# Public on purpose. It opens nothing: only a list written by this module carries its canary.
SUITE_SALT = "hermetic-suite-salt-not-a-secret"

# Invented tokens, one form of each length the gate checks. None is a word or a name.
SUITE_FORMS = ("vexmarrowq", "zzqx vexmarrowq", "zzqx tolliverq vexmarrowq")

NEEDS_SALT, NEEDS_DATA, NEEDS_WINDOWS = "salt", "data", "windows"

# {test id: (what it needs, why)}. Keep this short: each line is a claim pull requests do not check.
SKIPS: dict[str, tuple[str, str]] = {
    "test_privacy::test_no_form_collides_with_the_roster": (
        NEEDS_SALT, "asserts the real form list mutes no sitting member"),
    "test_privacy::test_no_form_collides_with_the_public_allowlist": (
        NEEDS_SALT, "asserts the real form list deletes no allowlisted speech"),
    "test_privacy::test_no_suppressed_name_is_written_anywhere_in_the_repo": (
        NEEDS_SALT, "scans the source tree for the real names"),
    "test_privacy::test_site_public_has_no_suppressed_surface": (
        NEEDS_SALT, "scans the published site for the real names"),
    "test_g1_alexandria_gpu_scripts::test_the_windowed_reader_selects_the_same_records_as_a_full_scan": (
        NEEDS_DATA, "reads the 107th Congress raw mirror, a release asset"),
    "test_g1_alexandria_gpu_scripts::test_the_crec_window_covers_a_congress_and_is_not_the_whole_lane": (
        NEEDS_DATA, "reads the CREC lane, which exists only on the operator's data volume"),
    "test_c_daily_backup::test_daily_backup_powershell_suite_quick": (
        NEEDS_WINDOWS, "runs the backup job, which exists only for Windows PowerShell"),
}

# These run hermetically against the synthetic list AND in the salted job against the committed one,
# because the committed list opening under the real salt is a claim of its own.
SALTED_TOO = (
    "test_privacy_lazy_gate::test_redaction_establishes_the_gate_on_first_use_when_a_salt_is_present",
    "test_privacy_lazy_gate::test_person_spans_establishes_the_gate_on_first_use_when_a_salt_is_present",
    "test_x12_privacy_canary::test_canary_telemetry_is_aggregate_and_contains_no_occurrences",
)


def salted_ids() -> list[str]:
    """Everything the job that holds the real salt runs."""
    return [name for name, (need, _why) in SKIPS.items() if need == NEEDS_SALT] + list(SALTED_TOO)


# --- the environment a test process sees ------------------------------------------------------
# A test must behave the same on a laptop and in Actions, and must never be able to page, post or
# spend. PRIVACY_SALT is passed only when the caller asked for the real gate.
_DROP_PREFIXES = ("GITHUB_", "RUNNER_", "ACTIONS_", "GH_", "BSKY_", "ANTHROPIC_", "VERCEL",
                  "PRIVACY_")
_DROP_NAMES = {"CI", "NTFY_TOPIC", "HEALTHCHECK_PING_URL", "POSTING_ENABLED", "ANNOUNCE_TEXT",
               "REPO", "ONSCRIPT_DRY_RUN", "ONSCRIPT_REPO", "ONSCRIPT_SCAN_CACHE", HERMETIC_ENV}


def child_env(base: dict, *, hermetic: bool, scratch: Path) -> dict:
    env = {key: value for key, value in base.items()
           if key.upper() not in _DROP_NAMES and not key.upper().startswith(_DROP_PREFIXES)}
    if hermetic:
        env["PRIVACY_TEST_SALT"] = SUITE_SALT
    elif base.get("PRIVACY_SALT"):
        env["PRIVACY_SALT"] = base["PRIVACY_SALT"]
    env["TMPDIR"] = env["TEMP"] = env["TMP"] = str(scratch)
    return env


# --- what the runner prepares once -------------------------------------------------------------
def write_form_list(directory: Path) -> Path:
    """The committed list's shape with synthetic contents. The hashing is done here rather than by
    calling pipeline.privacy, so a gate that hashes wrongly disagrees with its own list."""
    def mac(text: str) -> str:
        return hmac.new(SUITE_SALT.encode(), text.encode(), hashlib.sha256).hexdigest()

    doc = json.loads((ROOT / "data" / "reference" / "privacy-forms.json").read_text(encoding="utf-8"))
    doc["canary"] = mac("onscript-privacy-canary-v1")
    doc["forms"] = [mac(form) for form in SUITE_FORMS]
    path = Path(directory) / "privacy-forms.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def write_roster(directory: Path) -> Path:
    """The member roster, built by production's own merge from the committed term data.

    data/reference/roster.json is runtime-owned and ships only inside a 242 MB release asset. The
    committed date-effective roster holds the same members: on 2026-12-22 this merge reproduced the
    released file exactly, 555 of 555 entries with every field equal. So the tests need no download,
    no second copy that can go stale, and no network."""
    from pipeline import roster
    merged, _stats = roster.merge({}, [])
    if len(merged) < 500:
        raise RuntimeError(f"the committed roster yields only {len(merged)} members")
    path = Path(directory) / "roster.json"
    path.write_text(json.dumps(merged), encoding="utf-8")
    return path


def roster_restored() -> bool:
    """A roster restored from the release, and not the empty one a saltless process can leave."""
    path = ROOT / "data" / "reference" / "roster.json"
    try:
        return bool(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return False


def tree_state() -> set[str]:
    """git's view of the checkout, ignored files included, so a run can be held to leaving no trace."""
    listing = subprocess.run(["git", "status", "--porcelain", "--ignored"], cwd=ROOT, check=True,
                             capture_output=True, text=True, encoding="utf-8").stdout
    return {line for line in listing.splitlines()
            if "__pycache__" not in line and "tests/_tmp" not in line}


# --- inside one test process --------------------------------------------------------------------
def arm(forms: str | None, roster_path: str | None) -> None:
    """Point this process at the prepared files. Runs before the test file is loaded, because
    pipeline.site reads the roster when it is imported."""
    from pipeline import privacy, roster
    if forms:
        privacy.FORMS_PATH = Path(forms)
    if roster_path:
        roster._CACHE = Path(roster_path)


class Violation(RuntimeError):
    """A test process tried something that makes a parallel, offline suite unsafe."""


VIOLATIONS: list[str] = []
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "", None}


def _outside_host(event: str, args: tuple):
    address = args[1] if event == "socket.connect" else args[0]
    if isinstance(address, tuple):
        address = address[0]
    elif event == "socket.connect":
        return None                      # a unix socket path, never the network
    if isinstance(address, bytes):
        address = address.decode("ascii", "replace")
    return None if address in _LOCAL_HOSTS else address


def _written_path(event: str, args: tuple):
    if event == "open":
        path, mode, flags = args
        writes = (any(char in mode for char in "wax+") if isinstance(mode, str)
                  else bool((flags or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)))
        return path if writes else None
    if event in ("os.remove", "os.rename"):
        # A relative name with a directory handle is how TemporaryDirectory cleans up.
        return args[0] if args[-1] in (-1, None) else None
    return None


def guard_process() -> None:
    """Refuse the network, and record any write into the checkout.

    Test files run side by side, so a file one of them writes into the tree is a file another one
    can read half-written. `tests/_tmp*` is the one exception, for scratch a file keeps to itself.
    Only this process is watched; the processes a test starts are not."""
    root = os.path.realpath(ROOT)
    scratch = os.path.join(root, "tests", "_tmp")

    def hook(event: str, args: tuple) -> None:
        if event in ("socket.connect", "socket.getaddrinfo"):
            host = _outside_host(event, args)
            if host is not None:
                VIOLATIONS.append(f"tried to reach the network: {host}")
                raise Violation(f"tests are offline; refused to reach {host}")
            return
        path = _written_path(event, args)
        if not isinstance(path, (str, bytes, os.PathLike)):
            return
        real = os.path.realpath(os.fsdecode(path))
        if (real.startswith(root + os.sep) and not real.startswith(scratch)
                and "__pycache__" not in real):
            VIOLATIONS.append(f"wrote into the checkout: {os.path.relpath(real, root)}")

    sys.addaudithook(hook)
