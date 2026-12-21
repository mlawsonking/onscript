"""Add name form(s) to the Article XIII suppression list.

Adding a name is a REVIEWED COMMIT, not a secret edit — the list is version-controlled, diffable and
dated, and the diff shows only opaque hashes. (The rejected alternative, keeping the plaintext list
in an Actions secret, makes every incident a hand-edit of a secrets-UI blob with a second
plaintext copy that silently diverges.)

THE SALT IS CI-ONLY. It is held only as the `PRIVACY_SALT` GitHub Actions secret; there is no local
salt file. So the WRITE PATH runs in the `privacy-admit` workflow
(.github/workflows/privacy-admit.yml), which reads the forms from a one-time secret via
--forms-env, and uploads the updated hashes-only list as an artifact for a reviewed commit.

    python scripts/privacy_add.py --check "<first> <last>"         # gates (0)(a)(b), no salt needed
    python scripts/privacy_add.py --forms-env PRIVACY_ADD_FORMS --reason "..."   # CI: hash + write

--check runs gates (0), (a) and (b) on any machine WITHOUT the salt; the "already present" check
and the write need the salt and therefore happen in CI. In --forms-env mode the forms are read one
per line from that environment variable and are NEVER printed: output refers to `form #1`,
`form #2`, ... Never paste forms into this file, a comment, a test, or a commit message: the hashed
list is pointless if the plaintext sits in source three files away, and methodology.html publicly
claims the list "does not disclose the names".
(tests/test_privacy.py::test_no_suppressed_name_is_written_anywhere_in_the_repo enforces this.)

BEFORE ADDING A FORM, it must pass all three admission gates (see pipeline/privacy.py):
  (a) no roster member's name contains it        -> checked here and permanently in the test suite
  (b) it matches nothing in the public allowlist -> checked here and at every load()
  (c) an archive scan shows zero legitimate uses -> YOUR JOB: scan the Alexandria ledgers first.
      This is not a formality. `sebastian` fails (c) with 37 legitimate uses (Sebastian Gorka; the
      Arkansas county delegation "perry pope pulaski sebastian and yell") and must never be admitted.

The plaintext never touches the repo. Only the HMACs are written.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hmac
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import privacy  # noqa: E402


def _archive_hint(label: str) -> None:
    print(f"  [{label}] gate (c) is NOT machine-checked here — confirm zero legitimate uses in the "
          f"Alexandria ledgers before committing.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("forms", nargs="*", help="plaintext name forms (never written to disk)")
    ap.add_argument("--forms-env", metavar="NAME",
                    help="read the forms, one per line, from environment variable NAME instead of "
                         "argv; forms are then never printed (CI path: privacy-admit workflow)")
    ap.add_argument("--reason", default="private individuals named in members' statements (Art. XIII)")
    ap.add_argument("--check", action="store_true",
                    help="run gates (0)(a)(b) without the salt, write nothing")
    a = ap.parse_args(argv)

    if a.forms_env and a.forms:
        ap.error("--forms-env and positional forms are mutually exclusive")
    secret_mode = bool(a.forms_env)
    if secret_mode:
        raws = [ln for ln in (os.environ.get(a.forms_env) or "").splitlines() if ln.strip()]
        if not raws:
            print(f"environment variable {a.forms_env} is empty or unset — nothing to check")
            return 1
    else:
        raws = list(a.forms)
        if not raws:
            ap.error("give at least one form, or --forms-env NAME")

    doc = json.loads(privacy.FORMS_PATH.read_text(encoding="utf-8"))
    allow = json.loads(privacy.ALLOWLIST_PATH.read_text(encoding="utf-8")).get("allow") or []

    from pipeline import roster
    rmap = roster.load()
    if not rmap:
        # Gate (a) against an empty roster passes everything; that is a silent pass, not a check.
        # (A fresh CI checkout has no data/reference/roster.json until data-latest is restored.)
        print("REFUSED: the member roster is unavailable (data/reference/roster.json), so gate (a) "
              "cannot run. Restore the data-latest state first.")
        return 1

    # Gates (0), (a), (b) are pure functions of the plaintext and the reference files: no salt.
    passed: list[tuple[str, str]] = []          # (label, normalized form)
    for i, raw in enumerate(raws, 1):
        form = " ".join(privacy._tokens(raw))
        label = f"form #{i}" if secret_mode else (form or raw)
        if not form:
            print(f"  [{label}] empty after tokenization — skipped")
            continue
        n = len(form.split())
        if n > int(doc.get("max_form_tokens") or 3):
            print(f"  [{label}] {n} tokens exceeds max_form_tokens — raise it deliberately or narrow")
            return 1
        # (0) MINIMUM TWO TOKENS — the Article IV structural rule.
        #
        # The first cut of this gate admitted BARE SURNAMES, and adversarial review measured the
        # cost on the real corpus: a lone surname form would have muted 38 victim-free statements
        # (one form), 16 (another), 60 across the four — to protect 11. A surname is not a person;
        # it is a word that a person shares with counties, countries, colleagues and cities. Only a
        # multi-token span identifies an individual, and the same measurement shows the 2-token
        # spans carry ZERO collateral. This rule is structural, not a threshold: it cannot be tuned
        # to admit one more name, because there is no bare surname that is safe.
        if n < 2:
            print(f"  [{label}] REJECTED: single-token form. A bare surname collides with legitimate "
                  f"speech (measured: up to 38 victim-free statements per surname). Article IV "
                  f"forbids an instrument that mutes one side — use the full-name span.")
            return 1
        # (a) roster
        hit = [b for b, m in (rmap or {}).items()
               if form in " ".join(privacy._tokens((m or {}).get("name") or ""))]
        if hit:
            # In secret mode neither the form nor the colliding member is echoed: a member's name
            # containing the form would disclose the form.
            what = f"{len(hit)} sitting member(s)" if secret_mode else f"sitting member(s) {hit}"
            print(f"  [{label}] REJECTED: collides with {what} (Art. IV)")
            return 1
        # (b) allowlist
        bad = [s for s in allow if form in " ".join(privacy._tokens(s))]
        if bad:
            what = (f"{len(bad)} allowlisted legitimate phrase(s)" if secret_mode
                    else f"allowlisted legitimate phrase(s) {bad}")
            print(f"  [{label}] REJECTED: matches {what} (Art. IV)")
            return 1
        _archive_hint(label)
        passed.append((label, form))

    if a.check:
        print(f"\ncheck only: {len(passed)} form(s) passed gates (0)(a)(b). The \"already present\" "
              f"check and the write need the PRIVACY_SALT and happen in CI (privacy-admit workflow).")
        return 0

    # Only now is a hash needed: resolve the salt lazily (fail-closed, CI-only secret).
    salt = privacy._read_salt()
    if not hmac.compare_digest(privacy._mac_with(salt, privacy.CANARY_PLAINTEXT),
                                       str(doc.get("canary") or "")):
        print("REFUSED: the salt in this environment does not match the committed list's canary; "
              "writing would re-key the list and orphan every existing hash.")
        return 1
    present = set(doc.get("forms") or [])
    new = []
    for label, form in passed:
        h = privacy._mac_with(salt, form)
        if h in present or h in new:
            print(f"  [{label}] already present — skipped")
            continue
        new.append(h)

    if not new:
        print("\nnothing to add")
        return 0

    doc["forms"] = sorted(set(doc.get("forms") or []) | set(new))
    doc["canary"] = privacy._mac_with(salt, privacy.CANARY_PLAINTEXT)
    doc.setdefault("entries", []).append({
        "added": dt.date.today().isoformat(), "forms": len(new), "reason": a.reason,
    })
    privacy.FORMS_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nwrote {len(new)} form(s) to {privacy.FORMS_PATH} (hashes only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
