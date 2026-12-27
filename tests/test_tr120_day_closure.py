"""TR-120 (turnover rehearsal, 2026-12-22): the readiness gate over the year end and Congress turnover.

Two defects, both read from the collect manifest's closure evidence (readiness.day_closed):

  * A day whose baseline cannot carry a ratio was READY at one statement, so the morning pass
    published every weekend before the mirror's afternoon push and the thin reading was permanent.
    Production published 2026-12-19 on 2 statements (28 in the corpus on 2026-12-22) and 2026-12-20
    on 6 (48). The rehearsal published Sunday 2027-01-03, the first day of the 120th Congress, on 11
    of 233, and Thursdays 2027-01-07 and 01-14 the same way, because two holiday Thursdays pull the
    3-week Thursday median under MIN_JUDGEABLE_BASELINE.
  * A closed day holding nothing held every later day until it was MAX_WAIT_DAYS old.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from pipeline import readiness

# D+R+I statements a day, 2026-11-16 to 12-20, from the data-latest corpus of 2026-12-22 (pinned).
_START = date(2026, 11, 16)
_REAL = [int(v) for v in ("108 159 185 230 164 7 4 98 113 56 5 13 5 3 91 279 196 198 143 9 15 123 159 279 "
                          "262 280 28 3 171 229 260 282 223 28 48").split()]
# The rehearsal's year end: 2025 year-end volumes and January 2025 volumes on the 2026-27 calendar.
# Wed 2026-12-23 is set to 120, above its 76-statement bar: whether that day belongs in the holiday
# window is an open ruling and not this gate's subject. 12-25 holds nothing.
_REHEARSED = [int(v) for v in ("133 89 120 16 0 5 1 49 32 34 19 4 7 233 311 219 214 217 153 8 6 139 280 "
                               "328 341 234 13 21 224 194 265").split()]
COUNTS = {(_START + timedelta(days=i)).isoformat(): n for i, n in enumerate(_REAL + _REHEARSED)}


def _manifest(ran: str, pushed: str | None) -> dict:
    return {"kind": "collect", "generated_at": ran,
            "source_freshness": {"ok": True, "pushed_at": pushed}}


def _select(counts: dict, target: str, product: str, manifest):
    return readiness.select_target_day(counts, lambda d: d < target, product,
                                       closed=lambda d: readiness.day_closed(d, manifest))


def test_the_live_weekend_that_published_early_is_held_until_the_push():
    """The two instants are production's own: RUN A of 2026-12-21 11:04Z read the push of 12-20 10:39Z."""
    view = {**{d: n for d, n in COUNTS.items() if d < "2026-12-20"}, "2026-12-20": 6}
    before = _manifest("2026-12-21T11:04:00Z", "2026-12-20T10:39:00Z")
    sel = _select(view, "2026-12-20", "2026-12-20", before)
    assert sel["day"] is None
    assert "no upstream push since the day ended" in sel["reason"]
    assert sel["readiness"]["ready"] is False and sel["readiness"]["judgeable"] is False
    after = _manifest("2026-12-22T01:46:00Z", "2026-12-21T17:25:13Z")
    sel = _select({**view, "2026-12-20": 48}, "2026-12-20", "2026-12-20", after)
    assert sel["day"] == "2026-12-20" and sel["forced"] is False and sel["readiness"]["count"] == 48


def test_the_first_day_of_the_120th_is_not_published_on_a_fragment():
    view = {**{d: n for d, n in COUNTS.items() if d < "2027-01-03"}, "2027-01-03": 11}
    sel = _select(view, "2027-01-03", "2027-01-03", _manifest("2027-01-04T09:30:00Z", "2027-01-03T16:00:00Z"))
    assert sel["day"] is None


def test_holiday_thursdays_cannot_wave_a_session_thursday_through():
    """2027-01-07 and 01-14: the recent Thursday median is a holiday's, so the ratio is withheld."""
    for day, landed in (("2027-01-07", 10), ("2027-01-14", 17)):
        view = {**{d: n for d, n in COUNTS.items() if d < day}, day: landed}
        assert readiness.expected_volume(view, day)["judgeable"] is False
        nxt = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
        assert _select(view, day, day, _manifest(f"{nxt}T09:30:00Z", f"{day}T16:00:00Z"))["day"] is None
        done = _select({**view, day: COUNTS[day]}, day, day, _manifest(f"{nxt}T19:00:00Z", f"{nxt}T16:00:00Z"))
        assert done["day"] == day and done["readiness"]["count"] == COUNTS[day]


def test_the_open_day_hold_expires_unforced():
    """The transition path (docs/37 rule 4): a mirror that never pushes again cannot livelock the
    series, and the day publishes after MAX_WAIT_DAYS exactly as it did, neither forced nor degraded."""
    view = {**{d: n for d, n in COUNTS.items() if d < "2026-12-20"}, "2026-12-20": 6}
    stale = _manifest("2026-12-23T11:00:00Z", "2026-12-20T10:39:00Z")
    held = _select(view, "2026-12-20", "2026-12-21", stale)
    assert held["day"] is None
    sel = _select(view, "2026-12-20", "2026-12-22", stale)
    assert sel["day"] == "2026-12-20" and sel["forced"] is False


def test_missing_evidence_holds_nothing():
    """No manifest, an offline manifest, no clock argument: unknown is not open."""
    view = {**{d: n for d, n in COUNTS.items() if d < "2026-12-20"}, "2026-12-20": 6}
    for manifest in (None, {}, _manifest("2026-12-21T11:04:00Z", None),
                     {"generated_at": "2026-12-21T11:04:00Z", "source_freshness": {"ok": True, "note": "offline"}}):
        assert readiness.day_closed("2026-12-20", manifest) is None
        assert _select(view, "2026-12-20", "2026-12-20", manifest)["day"] == "2026-12-20"
    sel = readiness.select_target_day(view, lambda d: d < "2026-12-20", "2026-12-20")
    assert sel["day"] == "2026-12-20"


def test_a_busy_weekday_waits_for_the_push_too():
    """Reversed 2026-12-27. This test used to say a weekday past the 40% ratio publishes before the push,
    because "the ratio is its own evidence". It was not: these are production's own manifests. 2026-12-10
    went out on 108 statements and 2026-12-11 on 166; the corpus holds 263 and 281."""
    for day, landed, ran, pushed, closing_ran, closing_push in (
            ("2026-12-10", 108, "2026-12-11T20:00:27Z", "2026-12-10T20:36:35Z",
             "2026-12-12T18:49:22Z", "2026-12-11T21:48:53Z"),
            ("2026-12-11", 166, "2026-12-12T18:49:22Z", "2026-12-11T21:48:53Z",
             "2026-12-13T08:07:33Z", "2026-12-12T20:26:19Z")):
        view = {**{d: n for d, n in COUNTS.items() if d < day}, day: landed}
        nxt = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
        held = _select(view, day, day, _manifest(ran, pushed))
        assert held["readiness"]["judgeable"] is True and held["readiness"]["share"] >= readiness.READY_RATIO
        assert held["day"] is None and "no upstream push since the day ended" in held["reason"]
        done = _select({**view, day: COUNTS[day]}, day, nxt, _manifest(closing_ran, closing_push))
        assert done["day"] == day and done["forced"] is False
        # The wait ends: a mirror that never pushes again cannot hold it past MAX_WAIT_DAYS.
        late = (date.fromisoformat(day) + timedelta(days=readiness.MAX_WAIT_DAYS)).isoformat()
        assert _select(view, day, late, _manifest(ran, pushed))["day"] == day


def test_an_empty_closed_christmas_does_not_hold_the_day_after():
    view = {d: n for d, n in COUNTS.items() if n and d <= "2026-12-26"}
    assert "2026-12-25" not in view
    done = _manifest("2026-12-27T19:00:00Z", "2026-12-27T16:00:00Z")
    sel = _select(view, "2026-12-25", "2026-12-26", done)
    assert sel["day"] == "2026-12-26" and sel["forced"] is False
    # Nothing to do on the run right after Christmas, and nothing published for the empty day.
    only = _select({d: n for d, n in view.items() if d < "2026-12-26"}, "2026-12-25", "2026-12-25",
                   _manifest("2026-12-26T19:00:00Z", "2026-12-26T16:00:00Z"))
    assert only["day"] is None
    # Still un-final: a statement that lands later assembles it, ahead of anything newer.
    late = _select({**view, "2026-12-25": 1}, "2026-12-25", "2026-12-26", done)
    assert late["day"] == "2026-12-25"


def test_an_empty_session_weekday_still_holds():
    """The dead-man is not loosened: a judgeable day holding nothing is not `ready`, closed or not."""
    view = {d: n for d, n in COUNTS.items() if d < "2026-12-16"}
    view["2026-12-17"] = 250
    sel = _select(view, "2026-12-16", "2026-12-17", _manifest("2026-12-18T19:00:00Z", "2026-12-18T16:00:00Z"))
    assert sel["day"] is None and sel["reason"].startswith("2026-12-16 not ready")


def _replay(zero=()) -> tuple[dict, list]:
    """Three assemble passes a day over the rehearsed calendar, the mirror pushing at 16:00Z."""
    full = {d: (0 if d in zero else n) for d, n in COUNTS.items()}
    final = {d for d in full if d < "2026-12-21"}
    published, forced, push = {}, [], None
    day = date(2026, 12, 22)
    while day <= date(2027, 1, 20):
        for hour in (0, 7, 16, 19):
            now = datetime(day.year, day.month, day.day, hour, 30, tzinfo=timezone.utc)
            if hour == 16:
                push = now
                continue
            if push is None:
                continue
            seen = push.date().isoformat()
            view = {d: n for d, n in full.items() if n and d < seen}
            if full.get(seen):
                view[seen] = max(1, full[seen] // 20)
            product = (now.astimezone(readiness._NY) - timedelta(days=1)).date().isoformat()
            manifest = _manifest(now.isoformat(), push.isoformat())
            sel = readiness.select_target_day(view, lambda d: d in final, product,
                                              closed=lambda d: readiness.day_closed(d, manifest))
            if sel["day"]:
                final.add(sel["day"])
                published[sel["day"]] = view[sel["day"]]
                forced += [sel["day"]] if sel["forced"] else []
        day += timedelta(days=1)
    return published, forced


def test_the_rehearsed_turnover_publishes_every_day_on_its_whole_count():
    for zero in ((), ("2026-12-27",), ("2026-12-26", "2026-12-27"), ("2027-01-01", "2027-01-02"), ("2027-01-10",)):
        published, forced = _replay(zero)
        assert not forced, (zero, forced)
        for day, count in COUNTS.items():
            if not "2026-12-21" <= day <= "2027-01-18":
                continue
            if day in zero or not count:
                assert day not in published, day
            else:
                assert published.get(day) == count, (zero, day, published.get(day), count)


def test_a_month_the_collect_did_not_receive_closes_no_day_of_it():
    """A refused or absent month leaves the older mirror in place, so a fresh push proves nothing."""
    manifest = {"generated_at": "2026-12-28T01:00:00Z",
                "source_freshness": {"pushed_at": "2026-12-27T17:20:00Z"},
                "upstream_provenance": {"missing_months": []}}
    assert readiness.day_closed("2026-12-26", manifest) is True
    manifest["upstream_provenance"]["missing_months"] = ["2026-12"]
    assert readiness.day_closed("2026-12-26", manifest) is False
    counts = {"2026-12-26": 2}
    chosen = readiness.select_target_day(counts, lambda day: day < "2026-12-26", "2026-12-26",
                                         closed=lambda day: readiness.day_closed(day, manifest))
    assert chosen["day"] is None, chosen
