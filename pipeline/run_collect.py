"""RUN A "collect" (§2): pull+mirror congress-press -> normalize -> phrase engine -> ledger,
then submit/queue P1 extraction. Writes state (Release-asset-destined) + deterministic derived.

Dead-man semantics (§4 A1, §4 B9): stale upstream (>36h) -> proceed on mirror, degraded, ntfy;
daily volume anomalously low against what the day was expected to hold -> ntfy. The expectation
comes from `readiness.expected_volume`, the same owner the publication gate reads, so a page and a
hold can never disagree about whether a day is normal (S70). Skip-and-log throughout; never crash.
"""
from __future__ import annotations

import argparse
import statistics
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from pipeline import (collect_notes, config, deterministic, extract, fetch, llm, ops, readiness,
                      roster, runtime_environment, util)  # noqa: E402

STALE_HOURS = 36.0


def _volume_anomaly(statements, focus_day, *, maturity=None) -> dict:
    # Single definition in ops so collect and assemble compute the anomaly identically.
    return ops.volume_anomaly(statements, focus_day, maturity=maturity)


def collect(*, offline: bool, start: str, end: str, focus_day: str | None, do_extract: bool,
            reference_day: str | None = None) -> dict:
    freshness = {"ok": True, "note": "offline"} if offline else fetch.upstream_freshness()
    alerts = []
    degraded = False
    if not offline and freshness.get("ok"):
        if (freshness.get("age_hours") or 0) > STALE_HOURS:
            degraded = True
            alerts.append(f"upstream stale {freshness['age_hours']}h")
            ops.ntfy("OnScript collect", f"congress-press stale {freshness['age_hours']}h — running on mirror",
                     priority="high")

    # The restore ran in its own workflow step, so its cost arrives through the hand-off file
    # rather than a timer here. A first run (or a failed restore) simply has nothing to adopt.
    util.adopt_stage_timings()

    with util.stage_timer("mirror_pull"):
        if offline:
            records = fetch.load_mirror()
            pull = fetch.mirror_provenance()
        else:
            records, pull = fetch.pull_range(start, end)
            # merge with prior mirror months so the ledger stays a full-corpus function of raw
            records = fetch.load_mirror()

    # S74-11 (F7): merge members the cache has not seen (from the records just loaded and from the
    # committed term data) and correct chamber, rather than only ensuring a cache exists. A
    # write-once cache never named a member seated after it was built.
    roster.refresh(records)
    run_id = f"collect-{date.today().isoformat()}"
    # ONE CLOCK FOR THE WHOLE RUN (S73). The cursor, the sweep window and the maturity age are three
    # readings of the same question, "what is the last day that is actually over", and they used to
    # sample it separately. Sampling it once means a run that straddles New York midnight cannot
    # measure one day and age it against another, and it gives every test a frozen clock to pass in
    # (docs/37 rule 5).
    product_day = reference_day or util.product_day()
    # TR-120: judged here, against the run's one clock. On the first of a month upstream has no file
    # for it yet, which is a note; an absent month that holds a finished day is still a fault.
    not_started = collect_notes.months_not_started(pull.get("missing_months"), product_day)
    absent = pull.get("months_missing", 0) - len(not_started)
    if absent:
        alerts.append(f"{absent} months missing")
    # Dark: new official roll calls (words beside votes). Bounded in time, and never a reason to lose the day.
    if config.feature_on("words_beside_votes") and not offline:
        try:
            from . import words_votes
            words_votes.collect_new(config.DERIVED, today=product_day)
        except Exception as e:  # noqa: BLE001
            print(f"[roll-calls] skipped (skip-and-log): {e}")
    res = deterministic.run(records, run_id=run_id, focus_day=focus_day, source_freshness=freshness,
                            product_day=product_day)
    statements = res["statements"]
    focus_day = res["focus_day"]
    cursor = res["manifest"].get("focus_cursor") or {}
    sweep = res["manifest"].get("day_sweep") or {}
    # S74-17 P0: informational lines go to `notes`, never `alerts`; the status page opens an incident
    # on `alerts`, and these three opened one on most days since S73. collect_notes owns the wording.
    notes = [collect_notes.month_not_started(month, product_day) for month in not_started]
    if cursor.get("clamped"):
        # Not an alert. This is the normal, healthy shape of an evening run once the mirror has
        # pushed a few statements dated today, and it is recorded so the manifest shows the cursor
        # holding rather than looking like it never saw the newer day at all.
        notes.append(collect_notes.focus_held(focus_day, cursor["reason"]))
    if sweep.get("records_written") or sweep.get("boards_written"):
        notes.append(collect_notes.backfilled(sweep.get("records_written"), sweep.get("boards_written")))

    # RUN A meets the focus day while upstream is still delivering it, so the volume
    # comparison is gated on collection maturity. An immature day is logged, never paged: a
    # partial count is not a thin day. The upstream-stale alert above remains the dead-man for
    # a feed that has stopped. §S65.
    maturity = ops.collection_maturity(statements, focus_day, reference_day=product_day)
    # A focus day that has not happened yet is a defect in the cursor, and it is the one condition
    # here that is never a fact about upstream. It pages, because the last time it happened nothing
    # did: the 2026-09-09 run printed "-1 days old" inside a withheld-comparison line and skipped
    # 2026-09-08 in the same breath, and every workflow stayed green. Reachable now only through an
    # explicit --focus-day, since `readiness.resolve_focus_day` clamps the derived path.
    if maturity.get("future_focus_day"):
        alerts.append(f"focus day {focus_day} is dated after the product day {product_day}: the "
                      f"day cursor is ahead of the calendar")
        ops.ntfy("OnScript collect",
                 f"focus day {focus_day} is past the product day {product_day}; the cursor is ahead "
                 f"of the calendar and this day cannot be honestly aged",
                 priority="high")
    vol = _volume_anomaly(statements, focus_day, maturity=maturity)
    pct = int(config.NULL_SERVICE_VOLUME_RATIO * 100)
    if vol["anomalously_low"]:
        alerts.append(f"volume {vol['today']} < {pct}% of {vol['baseline_method']} "
                      f"{vol['baseline']:g}")
        ops.ntfy("OnScript collect",
                 f"low volume on {focus_day}: {vol['today']} against a {vol['baseline_method']} "
                 f"of {vol['baseline']:g}")
    elif vol.get("comparison") == "withheld":
        # Two ways to be withheld and they are not the same fact, so both are named. An immature
        # day is still landing; an unjudgeable baseline is too small to carry a ratio at all.
        why = (maturity["reason"] if not maturity["mature"] else
               f"the baseline cannot carry a ratio ({vol['baseline_method']}, "
               f"{vol['baseline']:g}, against a floor of "
               f"{readiness.MIN_JUDGEABLE_BASELINE})")
        notes.append(collect_notes.volume_withheld(focus_day, why, vol["today"]))

    extract_cost = {"skipped": True}
    if do_extract:
        sync = set(res["ledger"])
        _, extract_cost = extract.extract(statements, sync, util.read_json(config.TAXONOMY_FILE, {"topics": []})["topics"])
        if not llm.dry_run():  # pragma: no cover - real batch submission wired here when key present
            pass  # extraction batch already assembled by extract.extract in real mode

    manifest = dict(res["manifest"])
    manifest.update({"kind": "collect", "degraded": degraded, "volume": vol,
                     "extract": extract_cost, "alerts": alerts, "notes": notes,
                     "upstream_provenance": pull,
                     "stage_timings_s": util.stage_timings(),
                     "runtime_environment": runtime_environment.disclosure()})
    util.write_json(config.DERIVED / "manifest" / f"{run_id}.json", manifest)
    util.write_json(config.DERIVED / "manifest" / "collect-latest.json", manifest)
    return {"manifest": manifest, "focus_day": focus_day, "res": res, "volume": vol, "degraded": degraded}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--start", default=config.STAGE1_EPOCH)
    ap.add_argument("--end", default=date.today().isoformat())
    ap.add_argument("--focus-day", default=None)
    ap.add_argument("--skip-extract", action="store_true")
    args = ap.parse_args()
    out = collect(offline=args.offline, start=args.start, end=args.end,
                  focus_day=args.focus_day, do_extract=not args.skip_extract)
    m = out["manifest"]
    print(f"===== RUN A collect — focus {out['focus_day']} (dry_run={llm.dry_run()}) =====")
    print(f"days present:  {m['days_present']}")
    print(f"focus cursor:  {m.get('focus_cursor')}")
    print(f"day sweep:     {m.get('day_sweep')}")
    print(f"normalize:     {m['normalize']}")
    print(f"phrase engine: {m['phrase_engine']}")
    print(f"volume:        {m['volume']}")
    print(f"degraded:      {m['degraded']}   alerts: {m['alerts']}   notes: {m['notes']}")
    print(f"extract:       {m['extract']}")
    print(f"stage timings: {m['stage_timings_s']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
