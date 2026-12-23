"""The event alarm (docs/40): what sounds, what a gap does, what late releases do, and that off means off."""
from __future__ import annotations

import datetime as dt
import json
import tempfile
from pathlib import Path

import _suite  # noqa: F401  arms the synthetic privacy list
from pipeline import alarm, alarm_daily, alarm_page, config, deterministic, readiness, site, status_exports

START = dt.date(2026, 3, 2)
DAY = "2026-05-06"                     # a Wednesday, 65 days in
OFFICES = 10
EVENT = "The earthquake flattened homes. Rescue crews searched rubble. Survivors need shelter and blankets."
FILLER = "Our office opened a workshop about gardens and small farms, and neighbors attended number {n}."


def statement(party, office, day, text, *, seen=None, group=None, lane=1, syndicated=False):
    seen = seen or f"{alarm.shift(day, 1)}T02:00:00Z"
    return {"id": f"{party}{office}-{day}-{abs(hash((text, seen))) % 10 ** 8}", "published_at": day, "text": text,
            "lane": lane, "syndicated": syndicated, "observed_at": seen, "joint_group": group,
            "member": {"party": party, "bioguide": f"{party}{office:06d}", "name": None}}


def corpus(*, until=DAY, skip=(), extra=()):
    rows, day = [], START.isoformat()
    while day <= until:
        if dt.date.fromisoformat(day).weekday() < 5 and day not in skip:
            rows += [statement(party, office, day, FILLER.format(n=office))
                     for party in config.COMPOSITE_PARTIES for office in range(OFFICES)]
        day = alarm.shift(day, 1)
    return rows + list(extra)


def event(day=DAY, *, d=6, r=6, text=EVENT, **more):
    return [statement(party, 100 + office, day, text, **more)
            for party, count in (("D", d), ("R", r)) for office in range(count)]


def judged(rows, day=DAY, **more):
    return alarm_daily.judge(alarm_daily.Statements(rows), day, **more)[0]


def switched(public=False, private=False):
    """Set both switches for one call and put them back."""
    class Switch:
        def __enter__(self):
            self.saved = (config.FEATURES["event_alarm"], config.alarm_notice_enabled)
            config.FEATURES["event_alarm"] = public
            config.alarm_notice_enabled = lambda: private

        def __exit__(self, *_exc):
            config.FEATURES["event_alarm"], config.alarm_notice_enabled = self.saved
    return Switch()


# --- what sounds ------------------------------------------------------------------------------

def test_the_same_new_words_in_both_parties_sound():
    record = judged(corpus(extra=event()))
    assert record["status"] == "alarm"
    assert {"earthquake", "rubble", "shelter"} <= {row["word"] for row in record["words"]}


def test_an_ordinary_day_is_quiet():
    assert judged(corpus())["status"] == "quiet"


def test_one_party_alone_never_sounds():
    for d, r in ((10, 0), (0, 10), (10, 2), (2, 10)):
        assert judged(corpus(extra=event(d=d, r=r)))["status"] == "quiet", (d, r)


def test_the_parties_are_interchangeable():
    rows = corpus(extra=event(d=8, r=5))
    swapped = [{**row, "member": {**row["member"], "party": {"D": "R", "R": "D"}[row["member"]["party"]]}}
               for row in rows]
    one, other = judged(rows), judged(swapped)
    assert one["status"] == other["status"] == "alarm"
    assert [row["word"] for row in one["words"]] == [row["word"] for row in other["words"]]


def test_a_joint_release_is_one_source_however_many_sign_it():
    joint = event(d=8, r=8, group="joint:one")
    assert judged(corpus(extra=joint))["status"] == "quiet"


def test_words_already_in_use_do_not_sound():
    before = event(alarm.shift(DAY, -5), d=4, r=4)
    assert judged(corpus(extra=before + event()))["status"] == "quiet"


def test_the_same_date_last_year_does_not_sound():
    old = [row for row in corpus(until="2026-04-01")]
    last_year = [{**row, "id": "old" + row["id"], "published_at": alarm.shift(row["published_at"], -365)}
                 for row in old]
    yearly = event("2025-05-07")
    assert judged(last_year + yearly + corpus(extra=event()))["status"] != "alarm"


def test_an_alarm_does_not_repeat_the_next_day():
    after = alarm.shift(DAY, 1)
    rows = corpus(until=after, extra=event() + event(after))
    assert judged(rows, DAY)["status"] == "alarm"
    assert judged(rows, after)["status"] == "quiet"


def test_bluesky_floor_and_syndicated_text_never_count():
    assert judged(corpus(extra=event(lane=2)))["status"] == "quiet"
    assert judged(corpus(extra=event(syndicated=True)))["status"] == "quiet"


# --- gaps and late releases ---------------------------------------------------------------------

def test_a_missing_day_is_never_quiet():
    assert judged(corpus(skip=(DAY,)))["status"] == "not_measured"


def test_a_nearly_empty_day_is_never_quiet():
    rows = corpus(skip=(DAY,)) + [statement("D", 1, DAY, FILLER.format(n=1)), statement("R", 1, DAY, FILLER.format(n=1))]
    assert judged(rows)["status"] == "not_measured"


def test_a_missing_comparison_day_holds_the_alarm_and_names_the_day():
    gone = alarm.shift(DAY, -6)
    assert dt.date.fromisoformat(gone).weekday() < 5
    record = judged(corpus(skip=(gone,), extra=event()))
    assert record["status"] == "held" and record["missing_days"] == [gone]


def test_too_little_history_is_never_quiet():
    assert judged(corpus(until="2026-03-10"), "2026-03-10")["status"] == "not_measured"


def test_a_backfill_never_sounds():
    late = f"{alarm.shift(DAY, 6)}T00:00:00Z"
    assert judged(corpus(extra=event(seen=late)))["status"] == "quiet"


def test_the_last_moment_that_counts_is_three_days_after_the_day_ends():
    edge = readiness.day_end_utc(DAY) + dt.timedelta(days=alarm.LATE_DAYS)
    assert judged(corpus(extra=event(seen=edge.isoformat())))["status"] == "alarm"
    assert judged(corpus(extra=event(seen=(edge + dt.timedelta(seconds=1)).isoformat())))["status"] == "quiet"


def test_a_release_with_no_collection_time_is_not_counted():
    rows = event()
    for row in rows:
        row["observed_at"] = None
    assert judged(corpus(extra=rows))["status"] == "quiet"


def test_a_day_judged_again_later_gets_the_same_verdict():
    after = alarm.shift(DAY, 20)
    rows = corpus(extra=event())
    more = corpus(until=after, extra=event() + event(alarm.shift(DAY, 9), text="Dams failed near towns during floods."))
    assert judged(rows) == judged(more)


# --- the daily run ------------------------------------------------------------------------------

def run(rows, *, public=False, private=False, product_day=DAY, previous=None, log=None):
    sent = []
    path = log or Path(tempfile.mkdtemp()) / "alarm" / "log.json"
    with switched(public, private):
        verdicts = alarm_daily.run(rows, product_day=product_day, previous=previous, log_path=path,
                                   notify=lambda title, message: sent.append((title, message)) or True)
    return verdicts, sent, path


def test_off_reads_nothing_writes_nothing_and_sends_nothing():
    class Untouchable:
        def __iter__(self):
            raise AssertionError("the alarm read the statements while off")
    verdicts, sent, path = run(Untouchable())
    assert (verdicts, sent, path.exists()) == ([], [], False)


def test_both_switches_ship_off():
    assert config.FEATURES["event_alarm"] is False
    assert not config.env("EVENT_ALARM_NOTICE") and config.alarm_notice_enabled() is False


def test_the_private_switch_sends_one_notice_and_writes_nothing():
    rows = corpus(extra=event())
    _verdicts, sent, path = run(rows, private=True)
    assert len(sent) == 1 and not path.exists()
    assert f"On {DAY}" in sent[0][1] and "Democratic offices" in sent[0][1]
    seen = {"source_freshness": {"pushed_at": f"{alarm.shift(DAY, 1)}T03:00:00Z"}}
    assert run(rows, private=True, previous=seen)[1] == []
    unseen = {"source_freshness": {"pushed_at": f"{DAY}T03:00:00Z"}}
    assert len(run(rows, private=True, previous=unseen)[1]) == 1


def test_a_notice_that_fails_is_reported_without_its_words():
    with switched(private=True):
        try:
            alarm_daily.run(corpus(extra=event()), product_day=DAY, notify=lambda *_a: False)
        except RuntimeError as error:
            assert str(error) == "a notice was not delivered"
        else:
            raise AssertionError("a lost notice passed in silence")


def test_an_old_alarm_is_never_announced():
    later = alarm.shift(DAY, 9)
    assert run(corpus(until=later, extra=event()), private=True, product_day=later)[1] == []


def test_the_log_says_when_a_day_was_never_judged():
    rows = corpus(until=alarm.shift(DAY, 14), extra=event())
    _v, _s, path = run(rows, public=True)
    run(rows, public=True, product_day=alarm.shift(DAY, 12), log=path)
    log = json.loads(path.read_text(encoding="utf-8"))
    assert log["days"][DAY] == "alarm" and log["days"][alarm.shift(DAY, 4)] == "not_judged"
    assert [row["day"] for row in log["alarms"]] == [DAY] and log["through"] == alarm.shift(DAY, 12)


def test_a_sounded_alarm_stays_in_the_log():
    verdict = {"day": DAY, "status": "alarm"}
    log = alarm_daily.update_log({}, [verdict], DAY)
    log = alarm_daily.update_log(log, [{"day": DAY, "status": "quiet"}], DAY)
    assert log["days"][DAY] == "alarm" and log["alarms"] == [verdict]


def test_the_daily_run_calls_it_inside_the_safety_belt():
    source = Path(deterministic.__file__).read_text(encoding="utf-8")
    call = source.index("alarm_daily.run(")
    assert source.rindex("try:", 0, call) > source.index("[sweep] skipped")
    assert "type(e).__name__" in source[call:call + 500]


# --- what a reader may see ------------------------------------------------------------------------

def test_a_word_releases_capitalize_is_counted_and_not_shown():
    text = "The town mourns Quillfeather. Friends of Quillfeather gathered. Grief counselors arrived with candles."
    record, view = alarm_daily.judge(alarm_daily.Statements(corpus(extra=event(text=text))), DAY)
    assert record["status"] == "alarm" and "quillfeather" in {row["word"] for row in record["words"]}
    shown = alarm_daily.public_record(record, view)
    assert "quillfeather" not in json.dumps(shown).lower() and shown["new_words_withheld"] >= 1
    assert "quillfeather" not in alarm_daily.sentence(shown).lower()


def test_a_listed_place_is_shown():
    text = "Soldiers entered Ukraine."
    record, view = alarm_daily.judge(alarm_daily.Statements(corpus(extra=event(text=text))), DAY)
    assert "ukraine" in {row["word"] for row in alarm_daily.public_record(record, view)["words"]}


def test_no_listed_place_is_a_common_personal_name():
    assert not alarm_daily.places() & {"jordan", "georgia", "chad", "israel", "virginia", "austin", "dallas", "houston",
                                       "charlotte", "madison", "lincoln", "jackson", "cleveland", "washington"}


def test_offices_are_counted_once_each():
    rows = corpus(extra=event() + event(text=EVENT + " Donations are welcome."))
    record, view = alarm_daily.judge(alarm_daily.Statements(rows), DAY)
    row = alarm_daily.public_record(record, view)["words"][0]
    assert row["offices"] == {"D": 6, "R": 6}


# --- the page and the feed ----------------------------------------------------------------------

def log_with_alarm():
    record, view = alarm_daily.judge(alarm_daily.Statements(corpus(extra=event())), DAY)
    return alarm_daily.update_log({}, [alarm_daily.public_record(record, view)], DAY)


def test_the_feed_is_unchanged_without_a_log_and_gains_one_entry_per_alarm():
    days = [(DAY, {"top_synchronized": []})]
    plain = status_exports.watchlist_atom(days, [], site_url="https://example.test")
    assert plain == status_exports.watchlist_atom(days, [], site_url="https://example.test", alarm=None)
    log = log_with_alarm()
    held = {**log["alarms"][0], "day": "2026-05-01", "status": "held"}
    feed = status_exports.watchlist_atom(days, [], site_url="https://example.test",
                                         alarm={**log, "alarms": [held, *log["alarms"]]})
    assert feed.count("<entry>") == 1 and f"Event alarm: {DAY}" in feed


def test_the_page_shows_failed_marks_as_failed():
    record = json.loads(alarm_page.RECORD_PATH.read_text(encoding="utf-8"))
    html = alarm_page.body(record, log_with_alarm())
    assert html.count("<td>failed</td>") == sum(not mark["passed"] for mark in record["marks"])
    assert html.count("<td>passed</td>") == sum(mark["passed"] for mark in record["marks"])
    assert len(record["marks"]) == 8 and "What it cannot see" in html and DAY in html


def test_the_site_links_the_page_only_when_on():
    with switched(public=False):
        assert alarm_page.PATH not in site.page("t", "b")
    with switched(public=True):
        assert alarm_page.PATH in site.page("t", "b")
