"""Which Congresses name-index.yml rebuilds: the 119th and every one seated since, by the product day.

Prints one GITHUB_OUTPUT line: congresses=["119", "120"]. A literal list went stale the day the next
Congress was seated (S74-11, F2), so this is derived. The 119th stays because the public window and
the published pages still cover its days."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pipeline import util  # noqa: E402

FIRST = 119


def congresses(day: str) -> list[str]:
    return [str(n) for n in range(FIRST, util.congress_for_date(day) + 1)]


if __name__ == "__main__":
    print("congresses=" + json.dumps(congresses(util.product_day())))
