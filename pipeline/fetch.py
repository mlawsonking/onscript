"""A1: pull the congress-press corpus and mirror it (§4 A1, D3).

Each pull overwrites the month files it fetched, so the mirror is the upstream's current copy and not
an append-only record. The manifest keeps the upstream commit and each file's SHA-256.

Mirroring every pull into our own store is the resilience decision (§0/D3): the entire
symmetric two-party corpus rests on one volunteer repo, so we never depend on it being up
at run time — we depend on our mirror. Staleness of the upstream fires the dead-man switch.
"""
from __future__ import annotations

import json
import hashlib

from . import config, util

MIRROR = config.RAW / "congress-press"

# A month file only grows: across the 246 production collects committed through 2026-12-22 no month
# ever came back with fewer records than the pull before it. So a month that comes back with less
# than this share of what the mirror already holds is a broken or emptied response, not news.
MIN_KEPT_SHARE = 0.9


def data_pushed_at() -> str | None:
    """When upstream last committed release data, as ISO UTC; None when that cannot be read.

    `pushed_at` moves for any push, and the maintainer also pushes code: two such pushes landed on 2026-12-23.
    One just after midnight would say a day is complete when none of its late releases have arrived."""
    try:
        rows = json.loads(util.http_get(f"{config.CONGRESS_PRESS_API}/commits?path=data&per_page=1", timeout=30))
        return rows[0]["commit"]["committer"]["date"]
    except Exception:  # noqa: BLE001 - the caller falls back to pushed_at, as before
        return None


def upstream_freshness() -> dict:
    """Return {ok, pushed_at, data_pushed_at, age_hours} for the congress-press repo (dead-man input)."""
    try:
        data = json.loads(util.http_get(config.CONGRESS_PRESS_API, timeout=30))
        pushed = data.get("pushed_at")  # e.g. 2026-07-10T09:23:45Z
        from datetime import datetime, timezone
        dt = datetime.strptime(pushed, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        age_h = (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0
        return {"ok": True, "pushed_at": pushed, "data_pushed_at": data_pushed_at(), "age_hours": round(age_h, 2)}
    except Exception as e:
        return {"ok": False, "error": str(e), "pushed_at": None, "age_hours": None}


def source_revision() -> str:
    """Resolve the upstream default branch to one exact commit."""
    repo = json.loads(util.http_get(config.CONGRESS_PRESS_API, timeout=30))
    branch = repo.get("default_branch") or "main"
    commit = json.loads(util.http_get(f"{config.CONGRESS_PRESS_API}/commits/{branch}", timeout=30))
    revision = commit.get("sha")
    if not isinstance(revision, str) or len(revision) != 40:
        raise ValueError("upstream did not return an exact commit")
    return revision


def _fetch_month(year: int, month: int,
                 revision: str | None = None) -> tuple[list[dict] | None, dict | None]:
    url = config.CONGRESS_PRESS_MONTH_URL.format(year=year, month=month)
    if revision:
        url = url.replace("/main/", f"/{revision}/")
    try:
        raw, headers = util.http_get_metadata(url, timeout=90)
    except Exception:
        return None, None
    records = []
    for line in raw.decode("utf-8", errors="replace").splitlines():
        line = line.strip()
        if line:
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    # The month snapshot is overwritten by each pull, so the pull has to be at least as complete as
    # what it replaces. An empty 200, an HTML error page or a truncated file parses to few records
    # or none, and writing it would erase a month from the only store the pipeline depends on.
    target = MIRROR / f"{year}-{month:02d}.jsonl"
    held = sum(1 for _ in util.iter_jsonl(target)) if target.is_file() else 0
    if len(records) < held * MIN_KEPT_SHARE:
        print(f"[mirror] REFUSED {year}-{month:02d}: upstream returned {len(records)} record(s), the "
              f"mirror holds {held}. Keeping the mirror; the month is reported as missing.")
        return None, None
    MIRROR.mkdir(parents=True, exist_ok=True)
    util.write_jsonl(target, records, gzipped=False)
    return records, {
        "path": f"data/{year}/{year}-{month:02d}.jsonl",
        "url": url,
        "content_sha256": hashlib.sha256(raw).hexdigest(),
        "etag": headers.get("etag"),
        "collected_at": util.now_utc_iso(),
        "records": len(records),
    }


def fetch_month(year: int, month: int) -> list[dict] | None:
    """Return parsed records for one month while preserving the legacy call contract."""
    records, _provenance = _fetch_month(year, month)
    return records


def pull_range(start: str, end: str) -> tuple[list[dict], dict]:
    """Pull every month file in [start, end] (YYYY-MM-DD). Returns (records, stats)."""
    records: list[dict] = []
    months_present = 0
    months_missing = 0
    missing_months: list[str] = []
    revision = source_revision()
    files = []
    for (y, m) in util.daterange_months(start, end):
        recs, provenance = _fetch_month(y, m, revision)
        if recs is None:
            months_missing += 1
            missing_months.append(f"{y}-{m:02d}")
            continue
        months_present += 1
        records.extend(recs)
        files.append(provenance)
    stats = {"months_present": months_present, "months_missing": months_missing,
             "missing_months": missing_months,
             "records": len(records), "range": [start, end],
             "upstream_commit": revision, "files": files,
             "collected_at": util.now_utc_iso()}
    return records, stats


def load_mirror() -> list[dict]:
    """Read all mirrored month files (degraded-mode source when upstream is down, §4 A1)."""
    out: list[dict] = []
    if MIRROR.exists():
        for f in sorted(MIRROR.glob("*.jsonl")):
            out.extend(util.iter_jsonl(f))
    return out


def mirror_provenance() -> dict:
    """Describe the exact local mirror used by an offline collection."""
    files = []
    for path in sorted(MIRROR.glob("*.jsonl")):
        files.append({
            "path": path.as_posix(),
            "content_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "etag": None,
            "collected_at": None,
        })
    return {"mode": "offline-mirror", "upstream_commit": None, "files": files,
            "collected_at": util.now_utc_iso()}
