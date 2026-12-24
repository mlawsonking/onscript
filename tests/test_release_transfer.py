"""A failed transfer of the rolling release is never read as an empty release.

The release holds one copy of the state and the raw mirror and no history. Two workflow one-liners
turned a network error into a normal-looking result: a failed download was announced as "first run"
and the run went on to replace the good state, and a failed upload, which gh performs by deleting
the old asset first, was swallowed by `|| true`. These tests drive scripts/release_state.py with a
fake gh that behaves the way gh documents itself.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
_spec = importlib.util.spec_from_file_location("release_state", ROOT / "scripts" / "release_state.py")
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)


class FakeGh:
    """A release as a dict of name -> bytes. `fail` lists the verbs that fail, in call order."""

    def __init__(self, held, *, fail=(), corrupt=False):
        self.held, self.fail, self.corrupt = held, list(fail), corrupt
        self.sleeps, self.die_after, self.complete = [], None, []

    def __call__(self, args):
        """`die_after` kills the process after that many changes to the release."""
        verb = "api" if args[0] == "api" else args[1]
        if verb == "api" and "-X" in args:
            method, name = args[args.index("-X") + 1], None
            for held in self.held:
                if args[3].endswith("/" + self._id(held)):
                    name = held
            assert name, args
            data = self.held.pop(name)
            if method == "PATCH":
                new = args[args.index("-f") + 1].removeprefix("name=")
                assert new not in self.held, "GitHub refuses a rename onto a name in use"
                self.held[new] = data
            self._changed()
            return 0, "", ""
        failing = verb in self.fail
        if failing:
            self.fail.remove(verb)
        if verb == "api":
            if failing:
                return 1, "", "gh: Server Error (HTTP 502)"
            if self.held is None:
                return 1, "", "gh: Not Found (HTTP 404)"
            rows = [{"name": k, "state": "uploaded", "id": self._id(k), "size": len(v),
                     "digest": "sha256:" + hashlib.sha256(v).hexdigest()} for k, v in self.held.items()]
            return 0, json.dumps({"assets": rows}), ""
        if verb == "download":
            if failing:
                return 1, "", "HTTP 502"
            target = Path(args[args.index("--dir") + 1])
            target.mkdir(parents=True, exist_ok=True)
            for name, data in self.held.items():
                (target / name).write_bytes(data[:-1] if self.corrupt else data)
            return 0, "", ""
        if verb == "upload":
            paths = [Path(a) for a in args[3:] if a != "--clobber"]
            for path in paths:
                self.held.pop(path.name, None)        # deleted before the new bytes are sent
            if failing:
                return 1, "", "HTTP 500"
            self._changed()
            for path in paths:
                self.held[path.name] = path.read_bytes()
                self._changed()
            return 0, "", ""
        raise AssertionError(args)

    @staticmethod
    def _id(name):
        return hashlib.sha256(name.encode()).hexdigest()[:12]

    def _changed(self):
        if self.die_after is not None:
            self.die_after -= 1
            if self.die_after < 0:
                raise KeyboardInterrupt("runner killed")

    def sleep(self, seconds):
        self.sleeps.append(seconds)


def _fetch(gh, *, published=False):
    with tempfile.TemporaryDirectory() as td:
        directory = Path(td) / "_restore"
        days = Path(td) / "days"
        days.mkdir()
        if published:
            (days / "2026-12-24.json").write_text("{}")
        code = R.fetch(directory, run=gh, sleep=gh.sleep, published_days=days)
        return code, sorted(p.name for p in directory.iterdir()) if directory.is_dir() else []


def _good():
    return {"state.tar.gz": b"state", "raw.tar.gz": b"raw"}


def test_a_missing_release_is_a_first_run():
    assert _fetch(FakeGh(None)) == (0, [])


def test_a_missing_release_is_a_loss_once_days_have_been_published():
    assert _fetch(FakeGh(None), published=True)[0] == 1
    assert any(R.PUBLISHED_DAYS.glob("*.json")), "this repository has published, so a 404 stops the run"


def test_a_transient_failure_is_retried_and_then_verified():
    gh = FakeGh(_good(), fail=["api", "download"])
    assert _fetch(gh) == (0, ["raw.tar.gz", "state.tar.gz"])
    assert len(gh.sleeps) == 2


def test_a_persistent_failure_stops_the_run_instead_of_reading_as_empty():
    assert _fetch(FakeGh(_good(), fail=["download"] * 9))[0] == 1
    assert _fetch(FakeGh(_good(), fail=["api"] * 9))[0] == 1


def test_a_truncated_download_is_refused():
    assert _fetch(FakeGh(_good(), corrupt=True))[0] == 1


def test_a_release_that_lost_its_state_asset_is_still_fetched():
    assert _fetch(FakeGh({"raw.tar.gz": b"raw"})) == (0, ["raw.tar.gz"])


def _publish(gh):
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "state.tar.gz"
        path.write_bytes(b"new state")
        return R.publish([path], run=gh, sleep=gh.sleep)


def test_an_upload_that_fails_once_is_repaired_from_the_local_copy():
    gh = FakeGh(_good(), fail=["upload"])
    assert _publish(gh) == 0
    assert gh.held["state.tar.gz"] == b"new state"


def test_an_upload_that_keeps_failing_says_so():
    gh = FakeGh(_good(), fail=["upload"] * 9)
    assert _publish(gh) == 1
    assert gh.held == _good()                 # and the previous copy was never touched


def _sided(data):
    return {"state.tar.gz": data, "state.tar.gz.sha256": f"{hashlib.sha256(data).hexdigest()}  state.tar.gz\n".encode()}


def test_a_run_killed_at_any_point_leaves_a_complete_matching_pair():
    old, new = _sided(b"old state, complete"), _sided(b"new state, complete")
    outcomes, kills = set(), 0
    for step in range(40):
        gh = FakeGh(dict(old))
        gh.die_after = step
        with tempfile.TemporaryDirectory() as td:
            paths = []
            for name, data in new.items():
                (Path(td) / name).write_bytes(data)
                paths.append(Path(td) / name)
            try:
                code = R.publish(paths, run=gh, sleep=gh.sleep)
            except KeyboardInterrupt:
                kills, code = kills + 1, None
            gh.die_after = None
            directory = Path(td) / "_restore"
            assert R.fetch(directory, run=gh, sleep=gh.sleep) == 0
            got = {p.name: p.read_bytes() for p in directory.iterdir()}
            assert got in (old, new), f"killed after change {step}: {sorted(got)}"
            outcomes.add(got == new)
            # the next run repairs the release itself
            assert R.publish(paths, run=gh, sleep=gh.sleep) == 0 and gh.held == new
        if code == 0:
            break
    assert kills >= 6 and outcomes == {True, False}


def test_a_state_that_shrank_by_more_than_half_is_refused_unless_a_person_allows_it():
    gh = FakeGh({"state.tar.gz": b"x" * 5000})
    assert _publish(gh) == 1 and gh.held == {"state.tar.gz": b"x" * 5000}
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "state.tar.gz"
        path.write_bytes(b"small")
        assert R.publish([path], run=gh, sleep=gh.sleep, allow_shrink=True) == 0
    assert gh.held == {"state.tar.gz": b"small"}
    for name in ("collect.yml", "assemble.yml"):
        assert "--allow-shrink" not in (WORKFLOWS / name).read_text(encoding="utf-8")


def test_no_workflow_moves_the_release_around_the_verified_path():
    for path in sorted(WORKFLOWS.glob("*.yml")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            code = line.split("#", 1)[0]
            assert "gh release upload" not in code, f"{path.name}:{number}"
            if "gh release download" in code:      # alexandria-shards checks the sidecar and stops
                assert "||" not in code, f"{path.name}:{number}"


def test_a_failed_state_save_pages():
    text = (WORKFLOWS / "assemble.yml").read_text(encoding="utf-8")
    block = text[text.index("- name: Persist updated extraction cache"):]
    block = block[:block.index("- name: Attest")]
    assert "if ! python scripts/release_state.py publish" in block
    assert "ntfy.sh/${NTFY_TOPIC}" in block and "|| true" not in block


def test_a_posting_crash_is_recorded_then_reaches_the_dead_man():
    text = (WORKFLOWS / "post.yml").read_text(encoding="utf-8")
    crash, commit = text.index("crashed=true"), text.index("git add -- data/derived/manifest")
    fail, deadman = text.index("steps.posting.outputs.crashed"), text.index("- name: Dead-man")
    assert crash < commit < fail < deadman


def test_a_render_without_the_roster_is_not_committed():
    text = (WORKFLOWS / "post.yml").read_text(encoding="utf-8")
    assert text.index("json.load(open('data/reference/roster.json'))") < text.index("git add -- site/public")
