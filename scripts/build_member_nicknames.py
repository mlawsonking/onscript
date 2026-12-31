"""Build data/reference/member-nicknames.json: other names the member search finds someone by.

One rule for everyone who has held a seat since config.STAGE1_EPOCH. A name is added when the roster's own
source (unitedstates/congress-legislators) gives it in the person's `nickname` or `first` field, and it is
not already in the name the site shows. Nobody chooses names here.

INITIALS holds the one other kind: initials that the member's own official site uses for the member. The
releases held on 2026-12-31 were searched for the initials of all 557 members, which found two. "AOC" is not
in those releases and is on that member's own about page. Each has its address.

The source files must be the ones the committed roster was built from: the script rebuilds the roster from
them and stops when it differs. Run it again whenever the roster is refreshed.

    C:\\ProgramData\\miniconda3\\python.exe scripts/build_member_nicknames.py [--source-dir DIR]

DIR holds legislators-current and legislators-historical, as .yaml or as the .json form of the same data.
Without it they are fetched at the roster's pinned revision.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]

import build_date_effective_roster as roster_source  # noqa: E402
from pipeline import config, denominators, util  # noqa: E402

_YAML = roster_source._yaml_load
OUT = config.REFERENCE / "member-nicknames.json"
INITIALS = {
    "B001303": ("LBR", "https://www.bluntrochester.senate.gov/news/in-the-news/let-me-be-blunt-its-good-to-be-home/"),
    "G000600": ("MGP", "https://gluesenkampperez.house.gov/posts/"
                       "gluesenkamp-perez-visits-skamania-fish-hatchery-after-state-decision-to-close-it"),
    "O000172": ("AOC", "https://ocasio-cortez.house.gov/about"),
}


def words(name: str) -> list[str]:
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z]+", plain.replace(".", "").replace("'", ""))


def other_names(name: dict, shown: str) -> list[str]:
    """`nickname`, then each part of `first` ("Gabriel (Gabe)" has two), when not in the shown name."""
    found: list[str] = []
    for given in [name.get("nickname") or "", *re.split(r"[()]", name.get("first") or "")]:
        given = given.strip()
        letters = words(given)
        if len("".join(letters)) > 1 and not set(letters) <= set(words(shown)) and given not in found:
            found.append(given)
    return found


def read(source_dir: Path | None, revision: str) -> dict[str, bytes]:
    if source_dir is None:
        return {name: roster_source._fetch(revision, name) for name in roster_source.FILES}
    found = {}
    for name in roster_source.FILES:
        path = source_dir / name
        found[name] = (path if path.exists() else path.with_suffix(".json")).read_bytes()
    return found


def parse(data: bytes):
    return json.loads(data) if data.lstrip()[:1] == b"[" else _YAML(data)


def table(sources: dict[str, bytes], roster: dict) -> dict:
    offices, provenance = roster["offices"], roster["provenance"]
    people = [person for name in roster_source.FILES for person in parse(sources[name])]
    names = {}
    for person in people:
        bio = (person.get("id") or {}).get("bioguide")
        seats = (offices.get(bio) or {}).get("intervals") or []
        if not any((iv["end_exclusive"] or "9999") > config.STAGE1_EPOCH for iv in seats):
            continue
        found = [{"name": n, "source": "roster source"} for n in other_names(person["name"], offices[bio]["name"])]
        if bio in INITIALS:
            found.append({"name": INITIALS[bio][0], "source": INITIALS[bio][1]})
        if found:
            names[bio] = found
    return {"schema_version": 1, "source": provenance["source_url"], "revision": provenance["revision"],
            "license": provenance["license"], "names": dict(sorted(names.items()))}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-dir", type=Path)
    args = ap.parse_args()
    roster = denominators.load_roster()
    sources = read(args.source_dir, roster["provenance"]["revision"])
    roster_source._yaml_load = parse
    rebuilt = roster_source.build(sources, revision="", retrieved_at="", valid_through=None, split_affiliations=True)
    if rebuilt["offices"] != roster["offices"]:
        print("these files do not rebuild the committed roster, so nothing was written")
        return 1
    record = table(sources, roster)
    util.write_json(OUT, record)
    print(f"{len(record['names'])} members with another name")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
