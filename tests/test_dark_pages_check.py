"""The check of the switched-off pages: a clean build passes, a listed name fails without being printed, nothing
is skipped quietly, and the run leaves the flags and the repository as it found them.

The list is the suite's synthetic one. The roster, taxonomy and roll calls are the committed ones.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "tests")]

import _suite  # noqa: E402
import check_dark_pages as dark  # noqa: E402
from pipeline import build, config, denominators, member_pages, member_site, privacy, roll_calls, site, util  # noqa: E402

AS_OF = "2026-12-29"
MEMBER = "K000400"
PHRASE = "lower grocery prices for families"
LISTED = _suite.SUITE_FORMS[0]
OWN = ("Nothing in particular happened today, and this office has written more than twenty words of its own to say so, "
       "which is why these words are here.")


def release(day: str, text: str, n: int = 0, slug: str = "news", title: str = "") -> dict:
    office = denominators.active_interval(denominators.load_roster()["offices"][MEMBER], day)
    url = f"{office['official_url'].rstrip('/')}/{slug}/{day}-{n}"
    return {"id": util.statement_id(url, text), "lane": 1, "url": url, "title": title or f"A note from the office {n}",
            "text": text, "published_at": day, "joint_group": None, "syndicated": False,
            "member": {"bioguide": MEMBER, "party": "D"}}


def corpus() -> tuple[list[dict], dict]:
    """Three releases that repeat a phrase, one of them at an address that prints a listed name, and one release that
    names a bill on the day of its own roll call."""
    vote = next(r for r in roll_calls.load_store(roll_calls.SEED) if r["chamber"] == "house"
                and re.fullmatch(r"hr\d+", r["bill"]) and any(m[0] == MEMBER for m in r["members"]))
    statements = [release(day, f"Today we ask for {PHRASE}. {OWN} Number {n}.", n, slug)
                  for n, (day, slug) in enumerate((("2025-06-02", "news"), ("2025-07-07", f"meeting-{LISTED}"), ("2025-08-04", "news")))]
    statements.append(release(vote["date"], f"Today I voted on H.R. {vote['bill'][2:]}, and here is why. {OWN}", 9,
                              title=f"Statement on H.R. {vote['bill'][2:]}"))
    row = {"D": 4, "families_D": 4}
    return statements, {PHRASE: {"first_seen": {"date": "2025-06-02", "bioguide": None, "tie": []},
                                 "daily": {"2025-06-02": row, "2025-06-09": row}}}


def run(load=corpus, builders=None, arm=privacy.load) -> tuple[int, str]:
    """(exit code, everything printed), from a derived folder that holds one phrase page."""
    saved = config.DERIVED, config.STATE, dark.BUILDERS
    said = io.StringIO()
    with tempfile.TemporaryDirectory() as tmp:
        util.write_json(Path(tmp) / "derived" / "phrases" / f"{build.phrase_slug(PHRASE)}.json",
                        {"ngram": PHRASE, "slug": build.phrase_slug(PHRASE)})
        try:
            config.DERIVED, config.STATE = Path(tmp) / "derived", Path(tmp) / "state"
            dark.BUILDERS = builders or dark.BUILDERS
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                code = dark.check(load, as_of=AS_OF, arm=arm)
        finally:
            config.DERIVED, config.STATE, dark.BUILDERS = saved
    return code, said.getvalue()


def counts(said: str) -> dict[str, tuple[int, ...]]:
    return {m[1]: tuple(int(n.replace(",", "")) for n in m.groups()[1:]) for m in re.finditer(
        r"(\w+): ([\d,]+) pages, ([\d,]+) files read, ([\d,]+) releases linked, ([\d,]+) files with a hit", said)}


def says_nothing_private(said: str) -> bool:
    return not any(word in said for word in (LISTED, MEMBER, PHRASE, "http", ".html", ".json"))


@contextlib.contextmanager
def few_members():
    """A roster of 25, so a test that is about one page does not render every member's."""
    real = denominators.load_roster
    table = real()
    kept = [MEMBER, *sorted(table["offices"])[-24:]]
    denominators.load_roster = lambda: {**table, "offices": {bio: table["offices"][bio] for bio in kept}}
    try:
        yield {"member_pages": dark.build_member_pages}
    finally:
        denominators.load_roster = real


def small(page_text: str):
    """A builder of one page and one file."""
    def builder(statements, ledger, as_of):
        dark._write("x/page.html", page_text)
        util.write_json(site.DERIVED / "x.json", {"a": "b"})
        return {"x/page.html"}, {"x.json"}
    return builder


# --- the real builders ---------------------------------------------------------------------------------
def test_clean_pages_pass_and_the_run_leaves_no_trace():
    before, flags = _suite.tree_state(), dict(config.FEATURES)
    places = config.DERIVED, site.DERIVED, site.OUT, site._MEMBERS_RENDERED
    code, said = run()
    assert code == 0 and said.rstrip().endswith("PASS: no listed name is in the pages built in this run"), said
    found = counts(said)
    assert set(found) == {"member_pages", "member_search", "words_beside_votes"}, said
    pages, files, linked, hits = found["member_pages"]
    assert pages > 500 and files == 2 * pages and linked == 2 and hits == 0, "the masked release is counted, not linked"
    assert found["member_search"] == (1, 2, 0, 0) and found["words_beside_votes"] == (2, 4, 1, 0), said
    assert says_nothing_private(said), said
    assert config.FEATURES == flags and not any(flags[name] for name in dark.FLAGS)
    assert (config.DERIVED, site.DERIVED, site.OUT, site._MEMBERS_RENDERED) == places
    assert _suite.tree_state() == before


def test_a_listed_name_the_builders_let_through_fails_and_is_not_printed():
    """One corpus three times. It passes, then the record stops holding back the address that prints the name, then
    the page stops too. Each step puts the name in one more real file."""
    def members():
        with few_members() as builders:
            code, said = run(builders=builders)
        assert says_nothing_private(said), said
        return code, said.rstrip().splitlines()[-1].split(":")[0], counts(said)["member_pages"][2:]

    masked, link = member_pages.Links.masked, member_site._link
    assert members() == (0, "PASS", (2, 0))
    try:
        member_pages.Links.masked = lambda self, statement: False
        assert members() == (1, "FAIL", (2, 1)), "the record"
        member_site._link = lambda day, url, safe_url: f'<a href="{url}">{day}</a>'
        assert members() == (1, "FAIL", (3, 2)), "the record and the page"
    finally:
        member_pages.Links.masked, member_site._link = masked, link


# --- what the sweep reads --------------------------------------------------------------------------------
def test_a_name_is_found_however_the_file_writes_it():
    half, rest = LISTED[:5], LISTED[6:]
    hidden = f"{half}&#{ord(LISTED[5])};{rest}"
    for markup in (f"<p>{LISTED}</p>", f"<p>{hidden}</p>", f'<p title="{hidden}">x</p>',
                   '<script id="i" type="application/json">' + json.dumps(["a\n" + LISTED]) + "</script>"):
        code, said = run(builders={"one": small(markup)})
        assert code == 1 and counts(said)["one"][3] == 1 and LISTED not in said, markup
    assert run(builders={"one": small("<p>a clean page</p>")})[0] == 0
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "a.json"
        path.write_text(json.dumps({"k": ["a\n" + LISTED]}), encoding="utf-8")
        assert not privacy.is_suppressed(path.read_text(encoding="utf-8")), "the raw text alone would miss it"
        assert any(privacy.is_suppressed(text) for text in dark.readings(path))


# --- nothing is skipped quietly ---------------------------------------------------------------------------
def test_a_builder_that_raises_fails_and_only_the_type_is_printed():
    def broken(statements, ledger, as_of):
        print(f"[log] {LISTED}")
        print(f"[log] {LISTED}", file=sys.stderr)
        raise ValueError(f"about {LISTED}")
    code, said = run(builders={"one": broken, "two": small("<p>clean</p>")})
    assert code == 1 and "one: not built or not read (ValueError): FAIL" in said and LISTED not in said
    assert counts(said)["two"][3] == 0 and said.rstrip().endswith("FAIL"), "the others are still read"


def test_no_pages_and_a_missing_page_fail():
    def promises_more(statements, ledger, as_of):
        pages, files = small("<p>clean</p>")(statements, ledger, as_of)
        return pages | {"x/never-written.html"}, files
    for builder in (lambda *_: (set(), set()), promises_more):
        code, said = run(builders={"one": builder})
        assert code == 1 and "one: not built or not read (Incomplete): FAIL" in said, said


def test_one_member_page_that_fails_to_render_fails_the_check():
    """member_site.write_pages logs such a page and leaves it out, which is right for the daily run."""
    real = member_site.member_body

    def body(record, *rest):
        if record["bioguide"] == MEMBER:
            raise KeyError(MEMBER)
        return real(record, *rest)
    member_site.member_body = body
    try:
        with few_members() as builders:
            code, said = run(builders=builders)
    finally:
        member_site.member_body = real
    assert code == 1 and "(Incomplete): FAIL" in said and says_nothing_private(said), said


def test_an_empty_state_or_an_empty_list_is_not_a_pass():
    assert run(load=lambda: ([], {}))[0] == 2
    assert run(load=lambda: (corpus()[0], {}))[0] == 2

    def empty():
        privacy._HASHES = frozenset()
    try:
        code, said = run(arm=empty)
    finally:
        privacy.load()
    assert code == 2 and "PASS" not in said


# --- the real gate -------------------------------------------------------------------------------------------
def test_the_command_refuses_without_the_real_list():
    def command(**extra):
        env = _suite.child_env(dict(os.environ), hermetic=False, scratch=Path(tempfile.gettempdir())) | extra
        done = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_dark_pages.py")], env=env,
                              capture_output=True, text=True, encoding="utf-8")
        assert "PASS" not in done.stdout and "Traceback" not in done.stderr, done.stderr
        return done.returncode, done.stdout + done.stderr
    assert command(PRIVACY_SALT="")[0] == 1
    assert command(GITHUB_ACTIONS="true", PRIVACY_SALT="")[0] == 1
    # The committed list does not open with another key, whichever variable holds it.
    for wrong in ({"PRIVACY_SALT": _suite.SUITE_SALT}, {"PRIVACY_SALT": "x", "PRIVACY_TEST_SALT": _suite.SUITE_SALT}):
        code, said = command(GITHUB_ACTIONS="true", **wrong)
        assert code == 2 and "PrivacyGateError" in said and "nothing was checked" in said


# --- the workflow ---------------------------------------------------------------------------------------------
def test_the_workflow_starts_by_hand_only_and_keeps_nothing():
    text = (ROOT / ".github" / "workflows" / "dark-pages-check.yml").read_text(encoding="utf-8")
    document = yaml.safe_load(text)
    assert document[True] == {"workflow_dispatch": None}, "no other trigger and no inputs"
    assert document["permissions"] == {"contents": "read"}
    (job,) = document["jobs"].values()
    assert "permissions" not in job and "env" not in job and job["if"] == "github.ref == 'refs/heads/main'"
    steps = job["steps"]
    assert {s["uses"].split("@")[0] for s in steps if "uses" in s} == {"actions/checkout", "actions/setup-python"}
    assert steps[0]["with"]["persist-credentials"] is False
    runs = "\n".join(s["run"] for s in steps if "run" in s)
    assert not re.search(r"\bgit\b|\bgh\b|publish|upload|push|curl", runs), runs
    holders = [s["run"] for s in steps if "PRIVACY_SALT" in str(s)]
    assert holders == ["python scripts/check_dark_pages.py"] and text.count("secrets.") == 1
