"""Append the 2026-12-30 entries to the corrections log and set the count. Safe to run again.

The older entries are kept byte for byte: everything from the first new entry on is cut and written again.
Run: C:/ProgramData/miniconda3/python.exe scripts/corrections_2026_12/merge_entries.py
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LOG = REPO / "data" / "reference" / "corrections.json"
COUNT = REPO / "data" / "reference" / "corrections-count.json"
ENTRIES = REPO / "docs" / "corrections-2026-12" / "entries"


def main() -> None:
    raw = LOG.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    new = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(ENTRIES.glob("*.json"))]
    ids = [e["correction_id"] for e in new]
    assert len(set(ids)) == len(ids), "two entries share an id"
    old = [e for e in json.loads(text) if e["correction_id"] not in ids]

    marks = [text.find(f'"correction_id": "{i}"') for i in ids]
    first = min((m for m in marks if m >= 0), default=-1)
    end = text.rfind("\n {", 0, first) if first >= 0 else text.rstrip().rfind("\n]")
    head = text[:end].rstrip().rstrip(",")
    block = json.dumps(new, ensure_ascii=False, indent=1)[1:]
    out = f"{head},{block}\n"
    assert json.loads(out) == old + new, "an older entry would change"

    count = json.dumps({"schema_version": 1, "count": len(old) + len(new)}, indent=2) + "\n"
    for path, body in ((LOG, out), (COUNT, count)):
        path.write_bytes((body.replace("\n", "\r\n") if crlf else body).encode("utf-8"))
    print(f"{len(old)} kept, {len(new)} new, {len(old) + len(new)} in the log")


if __name__ == "__main__":
    main()
