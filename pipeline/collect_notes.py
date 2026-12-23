"""The informational notes RUN A records in its manifest, owned beside the writer (S74-17 P0).

`run_collect.collect` keeps two lists. `alerts` holds faults and paged conditions (upstream stale,
months missing, a focus day after the product day, anomalously low volume); the status page opens an
incident on them. `notes` holds healthy, informational facts that used to share the `alerts`
list and so opened an incident on most days since S73: the cursor holding at the last complete day,
a sweep that backfilled earlier days, and a volume comparison withheld on an immature day. TR-120
adds a fourth: a month file upstream has not started because no day of that month is over yet.

The writer composes each note with the functions below, so the prefixes that classify a manifest
written before this change (whose notes sit inside `alerts`) cannot drift from what the writer emits
(docs/37 rule 1). Stdlib only, so the status renderer can import it without pulling in the collector.
"""
from __future__ import annotations

FOCUS_HELD = "focus held at "
BACKFILLED = "backfilled day records "
VOLUME_WITHHELD = "volume comparison withheld on "
MONTH_NOT_STARTED = "month file not started upstream: "
NOTE_PREFIXES = (FOCUS_HELD, BACKFILLED, VOLUME_WITHHELD, MONTH_NOT_STARTED)


def focus_held(focus_day: str, reason: str) -> str:
    return f"{FOCUS_HELD}{focus_day}: {reason}"


def backfilled(records_written, boards_written) -> str:
    return (f"{BACKFILLED}{records_written} and silence boards {boards_written} that earlier runs left "
            f"unwritten")


def volume_withheld(focus_day: str, why: str, today) -> str:
    return f"{VOLUME_WITHHELD}{focus_day}: {why} ({today} statements)"


def month_not_started(month: str, product_day: str) -> str:
    return f"{MONTH_NOT_STARTED}{month} (the last finished day is {product_day})"


def months_not_started(missing, product_day: str) -> list[str]:
    """The absent months that are not a fault: no day of them is over yet. The mirror creates a month's file with the month's first statement, so
    on the first of a month the pull always asks for a file that cannot exist yet. That opened an
    incident and turned the status page red on 2026-12-01. The clock is the run's own product day."""
    return [month for month in missing or () if month > product_day[:7]]


def is_note(line) -> bool:
    return isinstance(line, str) and line.startswith(NOTE_PREFIXES)


def real_alerts(collect_manifest: dict) -> list | None:
    """The fault alerts of a collect manifest, whichever schema wrote it. None when the manifest
    carries no `alerts` field at all (unavailable, never a clean reading)."""
    alerts = (collect_manifest or {}).get("alerts")
    if alerts is None:
        return None
    return [a for a in alerts if not is_note(a)]
