"""Build the pages of three switched-off features and read every one against the real privacy list.

    python scripts/check_dark_pages.py          (only inside GitHub Actions, see .github/workflows/dark-pages-check.yml)

WHY. member_pages, member_search and words_beside_votes are merged but off, so no daily run builds their pages
and the sweep in tests/test_privacy.py never reads them. This builds them as the daily runs would, from the
released state, into a temporary folder that is deleted afterwards. The flags are on in this process only.

WHAT IS PUBLIC. The log of this run. It prints counts, PASS or FAIL, and the type of an error. It never prints
a name, a phrase, an address, a file name, a member id or the text of an error. The builders' own log lines
can carry some of those, so they are thrown away.

NO SKIP-AND-LOG. The daily runs leave out an optional page that fails. Here a builder that raises, a page that
is missing and a feature with no pages are all failures, because a page nobody read is not a page that passed.

There is no option for another list. Only test code passes its own `arm` to `check`.
"""
from __future__ import annotations

import contextlib
import html
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline import config, member_pages, member_search, member_site, privacy, scan_cache, util, words_votes  # noqa: E402

FLAGS = ("member_pages", "member_search", "words_beside_votes")

_TAG = re.compile(r"<[^>]+>")
_HREF = re.compile(r'href="([^"]+)"')
_EMBEDDED = re.compile(r'(?s)<script[^>]*type="application/json"[^>]*>(.*?)</script>')


class Incomplete(RuntimeError):
    """A builder finished without writing everything it owes."""


# --- the builders: the calls the daily runs make, without their skip-and-log ------------------------------
def _write(path: str, text: str) -> None:
    from pipeline import site
    target = site.OUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def build_member_pages(statements, ledger, as_of: str) -> tuple[set[str], set[str]]:
    """(pages owed, derived files owed). pipeline/deterministic.py, then the members/ part of site.build_site."""
    from pipeline import site
    # No time budget: a slow runner is not a privacy finding, and the workflow has its own limit.
    member_pages.refresh(statements, ledger, as_of=as_of, out_dir=site.DERIVED, force=True, budget_s=None)
    listed = util.read_json(site.DERIVED / "members" / "index.json")["members"]
    site._MEMBERS_RENDERED = True
    member_site.write_pages(site.OUT, site.DERIVED, page=site.page, safe_url=site._safe_http_url,
                            slugs={slug for slug, _ in site.phrase_records()})
    names = {"members/index", *(f"members/{m['bioguide']}" for m in listed)} if listed else set()
    return {f"{n}.html" for n in names}, {f"{n}.json" for n in names}


def build_member_search(statements, ledger, as_of: str) -> tuple[set[str], set[str]]:
    """The raw mirror is not read here, so the count of releases that came without text is zero on these pages.
    It is a number and nothing else."""
    from pipeline import site
    member_search.refresh(statements, (), as_of=as_of, out_dir=site.DERIVED)
    written = [p.relative_to(site.OUT).as_posix() for p in (site.OUT / "members").glob("*.html")]
    found = member_search.section(util.read_json(site.DERIVED / member_search.FILENAME),
                                  safe_url=site._safe_http_url, written=written)
    _write("phrases/search.html", site.page(
        "OnScript · Search", site.phrase_search_body(site.phrase_search_index(), found), depth=1,
        description="Search members of Congress and tracked political phrases.", path="phrases/search.html"))
    return {"phrases/search.html"}, {member_search.FILENAME}


def build_words_beside_votes(statements, ledger, as_of: str) -> tuple[set[str], set[str]]:
    """The committed roll calls only. `words_votes.collect_new`, which asks the network for newer ones, is not called."""
    from pipeline import site
    words_votes.build(statements, site.DERIVED)
    bills = [row["bill"] for row in util.read_json(site.DERIVED / "votes" / "index.json")["bills"]]
    site.render_votes()
    if not bills:
        return set(), set()
    return ({"votes/index.html", *(f"votes/{b}.html" for b in bills)},
            {"votes/index.json", *(f"votes/bills/{b}.json" for b in bills)})


# Members first: the search page links the member pages that exist.
BUILDERS = {"member_pages": build_member_pages, "member_search": build_member_search,
            "words_beside_votes": build_words_beside_votes}


# --- the sweep ---------------------------------------------------------------------------------------------
def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def readings(path: Path):
    """Every way a reader or a machine can read the file. The raw text is not enough: an entity, a tag or a JSON
    escape in the middle of a name hides it there."""
    raw = path.read_text(encoding="utf-8")
    yield raw
    if path.suffix == ".json":
        yield from _strings(json.loads(raw))
        return
    yield html.unescape(raw)
    yield html.unescape(_TAG.sub(" ", raw))
    for block in _EMBEDDED.findall(raw):
        yield from _strings(json.loads(block))


def sweep(pages: list[Path], derived: list[Path], addresses: set[str]) -> dict:
    linked: set[str] = set()
    hits = 0
    for path in [*pages, *derived]:
        hits += any(privacy.is_suppressed(text) for text in readings(path))
        if path.suffix == ".html":
            linked |= addresses & {html.unescape(h) for h in _HREF.findall(path.read_text(encoding="utf-8"))}
    return {"pages": len(pages), "files": len(pages) + len(derived), "linked": len(linked), "hits": hits}


# --- one run -----------------------------------------------------------------------------------------------
@contextlib.contextmanager
def _quiet():
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        yield


@contextlib.contextmanager
def _dark_site(work: Path):
    """The three flags on and every output path inside `work`, for as long as this block runs."""
    from pipeline import site
    flags = {name: config.FEATURES[name] for name in FLAGS}
    saved = config.DERIVED, site.DERIVED, site.OUT, site._MEMBERS_RENDERED
    try:
        config.FEATURES.update(dict.fromkeys(FLAGS, True))
        config.DERIVED = site.DERIVED = work / "derived"
        site.OUT = work / "public"
        yield site
    finally:
        config.FEATURES.update(flags)
        config.DERIVED, site.DERIVED, site.OUT, site._MEMBERS_RENDERED = saved


def _one_feature(name: str, site, statements, ledger, as_of: str, addresses: set[str]) -> dict:
    with _quiet():
        owed_pages, owed_files = BUILDERS[name](statements, ledger, as_of)
        pages, files = [site.OUT / p for p in sorted(owed_pages)], [site.DERIVED / p for p in sorted(owed_files)]
        if not pages or not files or not all(p.is_file() for p in (*pages, *files)):
            raise Incomplete
        return sweep(pages, files, addresses)


def load_state() -> tuple[list[dict], dict]:
    """The files RUN B reads, from where archive_restore puts them."""
    return (list(util.iter_jsonl(config.STATE / "statements.jsonl.gz")),
            util.read_json(config.STATE / "ledger.json", {}))


def check(load=load_state, *, as_of: str | None = None, arm=privacy.load) -> int:
    """0 when every page of every feature was built, read and clean; 1 when not; 2 when the check could not start."""
    try:
        with _quiet():
            arm()
            if not privacy._HASHES:
                raise Incomplete                     # an empty list would pass every page
            statements, ledger = load()
            if not statements or not ledger:
                raise Incomplete
            as_of = as_of or util.product_day()
            addresses = {s["url"].strip() for s in statements if s.get("url")}
            phrases = config.DERIVED / "phrases"
            privacy.activate_scan_cache()            # read only: flush is never called
    except Exception as error:  # noqa: BLE001  the type only, because the text can carry what the list protects
        print(f"The privacy list or the released state could not be opened: {type(error).__name__}")
        print("FAIL: nothing was checked")
        return 2
    print(f"{len(statements):,} releases and {len(ledger):,} ledger phrases loaded", flush=True)
    failed = False
    try:
        with tempfile.TemporaryDirectory(prefix="onscript-dark-pages-", ignore_cleanup_errors=True) as name:
            work = Path(name).resolve()
            if ROOT in work.parents:
                raise Incomplete
            shutil.copytree(phrases, work / "derived" / "phrases")
            with _dark_site(work) as site:
                for feature in BUILDERS:
                    began = time.monotonic()
                    try:
                        row = _one_feature(feature, site, statements, ledger, as_of, addresses)
                    except Exception as error:  # noqa: BLE001
                        failed = True
                        print(f"{feature}: not built or not read ({type(error).__name__}): FAIL", flush=True)
                        continue
                    failed |= bool(row["hits"])
                    print(f"{feature}: {row['pages']:,} pages, {row['files']:,} files read, {row['linked']:,} releases linked, "
                          f"{row['hits']:,} files with a hit: {'FAIL' if row['hits'] else 'PASS'} "
                          f"({time.monotonic() - began:.0f}s)", flush=True)
    except Exception as error:  # noqa: BLE001
        failed = True
        print(f"The check stopped early ({type(error).__name__})")
    finally:
        scan_cache.deactivate()
    print("FAIL" if failed else "PASS: no listed name is in the pages built in this run")
    return int(failed)


def require_real_gate() -> None:
    """Fail closed. The real list needs GitHub Actions and its secret; any other key fails the gate's own canary."""
    if (os.environ.get("GITHUB_ACTIONS") != "true" or not os.environ.get("PRIVACY_SALT", "").strip()
            or os.environ.get("PRIVACY_TEST_SALT")):
        raise SystemExit("This runs only in GitHub Actions with PRIVACY_SALT. Nothing was checked.")


if __name__ == "__main__":
    require_real_gate()
    raise SystemExit(check())
