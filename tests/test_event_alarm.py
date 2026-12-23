"""The event alarm (docs/40): what sounds, what a gap does, what late releases do, and that off means off."""
from __future__ import annotations

import contextlib
import datetime as dt
import io
import json
import re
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
            "url": f"https://office{office}.example.gov/{party.lower()}/{day}",
            "lane": lane, "syndicated": syndicated, "observed_at": seen, "joint_group": group,
            "member": {"party": party, "bioguide": f"{party}{office:06d}", "name": f"Member {party}{office}"}}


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

def run(rows, *, public=False, private=False, product_day=DAY, previous=None, log=None, works=True):
    sent = []
    path = log or Path(tempfile.mkdtemp()) / "alarm" / "log.json"
    with switched(public, private):
        state = alarm_daily.run(rows, product_day=product_day, previous=previous, log_path=path,
                                notify=lambda message: sent.append(message) or works)
    return {"event_alarm": state}, sent, path


def test_off_reads_nothing_writes_nothing_and_sends_nothing():
    class Untouchable:
        def __iter__(self):
            raise AssertionError("the alarm read the statements while off")
    manifest, sent, path = run(Untouchable())
    assert (manifest["event_alarm"], sent, path.exists()) == (None, [], False)


def test_both_switches_ship_off():
    assert config.FEATURES["event_alarm"] is False
    assert not config.env("EVENT_ALARM_NOTICE") and config.alarm_notice_enabled() is False


def test_the_private_switch_sends_one_notice_and_writes_nothing():
    rows = corpus(extra=event())
    manifest, sent, path = run(rows, private=True)
    assert len(sent) == 1 and not path.exists()
    assert f"On {DAY}" in sent[0] and "Democratic offices" in sent[0]
    for product_day in (DAY, alarm.shift(DAY, 1), alarm.shift(DAY, 2), alarm.shift(DAY, 3)):
        manifest, sent, _path = run(rows, private=True, product_day=product_day, previous=manifest)
        assert sent == [], product_day


def test_releases_an_earlier_run_held_but_did_not_judge_still_sound():
    """The evening run holds the day's releases while its product day is the day before."""
    rows = corpus(extra=event(seen=f"{DAY}T18:00:00Z"))
    manifest, sent, _path = run(rows, private=True, product_day=alarm.shift(DAY, -1))
    assert sent == []
    assert len(run(rows, private=True, previous=manifest)[1]) == 1


def test_a_notice_that_was_not_delivered_is_sent_again():
    rows = corpus(extra=event())
    manifest, sent, _path = run(rows, private=True, works=False)
    assert len(sent) == 1
    manifest, sent, _path = run(rows, private=True, previous=manifest)
    assert len(sent) == 1 and run(rows, private=True, previous=manifest)[1] == []


def test_a_held_alarm_that_sounds_once_the_gap_is_filled_is_told_again():
    gone = alarm.shift(DAY, -6)
    manifest, sent, _path = run(corpus(skip=(gone,), extra=event()), private=True)
    assert len(sent) == 1 and "held, not sounded" in sent[0]
    _manifest, sent, _path = run(corpus(extra=event()), private=True, previous=manifest)
    assert len(sent) == 1 and "held" not in sent[0]


def test_the_public_manifest_does_not_say_which_days_sounded():
    alarmed, quiet = (run(rows, private=True)[0]["event_alarm"] for rows in (corpus(extra=event()), corpus()))
    assert alarmed["codes"].keys() == quiet["codes"].keys() and len(alarmed["codes"]) == alarm.LATE_DAYS + 1
    assert all(re.fullmatch("[0-9a-f]{32}", code) for code in alarmed["codes"].values())
    again = run(corpus(), private=True)[0]["event_alarm"]
    assert not set(again["codes"].values()) & set(quiet["codes"].values())      # two manifests cannot be compared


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
    verdict = log_with_alarm()["alarms"][0]
    log = alarm_daily.update_log({}, [verdict], DAY)
    log = alarm_daily.update_log(log, [{"day": DAY, "status": "quiet"}], DAY)
    assert log["days"][DAY] == "alarm" and log["alarms"] == [verdict]


def test_the_daily_run_calls_it_inside_the_safety_belt():
    source = Path(deterministic.__file__).read_text(encoding="utf-8")
    call = source.index("alarm_daily.run(")
    assert source.rindex("try:", 0, call) > source.index("[sweep] skipped")
    assert "type(e).__name__" in source[call:call + 500]
    assert source.index("span_scan, alarm_state = privacy.span_stats(), None") < call   # the manifest cannot hint


# --- what a reader may see ------------------------------------------------------------------------

def shown_words(text):
    record, view = alarm_daily.judge(alarm_daily.Statements(corpus(extra=event(text=text))), DAY)
    assert record["status"] == "alarm", text
    public = alarm_daily.public_record(record, view)
    return json.dumps(public, ensure_ascii=False).lower() + alarm_daily.sentence(public).lower(), record, public


def test_a_name_is_counted_and_never_shown():
    rest = " Grief counselors arrived with candles."
    for text, name in (
            ("The town mourns Quillfeather. Friends of Quillfeather gathered.", "quillfeather"),
            ("We mourn Quillfeather. https://a.gov/quillfeather-dies and quillfeather@a.gov", "quillfeather"),
            ("We mourn Quillfeather. #quillfeather", "quillfeather"),
            ("Officer Bakerly died. Neighbors left flowers at the bakerly shop.", "bakerly"),
            ("The town mourns Quillf\u00e9ather today.", "ather"),
            ("The town mourns Quillfe\u0301ather today.", "ather"),
            ("The town mourns Quill\u00adfeather today.", "feather"),
            ("We mourn Quillfeather. See www.facebook.com/quillfeather or a.com/quillfeather", "quillfeather"),
            ("Neighbors remember O\u2019Quillfeather fondly.", "quillfeather"),
            ("Agents detained Kenya Quillfeather. Kenya is home.", "kenya")):
        everything, _record, public = shown_words(text + rest)
        assert name not in everything, text
        assert public["words"], text


def test_a_word_half_the_releases_capitalize_is_not_shown():
    known = frozenset()
    lower, upper = ({"text": text} for text in ("The rosefield opened.", "The Rosefield opened."))
    assert alarm_daily.may_show("rosefield", [lower, lower, upper], known)
    assert not alarm_daily.may_show("rosefield", [lower, upper], known)
    assert not alarm_daily.may_show("rosefield", [lower, {"text": "https://a.gov/rosefield"}], known)


def test_a_suppressed_form_is_never_shown_and_leaves_the_log():
    form = _suite.SUITE_FORMS[0]
    assert not alarm_daily.may_show(form, [{"text": f"the {form} opened"}] * 9, frozenset([form]))
    log = log_with_alarm()
    log["alarms"][0]["words"][0]["word"] = form
    log["alarms"][0]["receipts"]["D"][0]["url"] = f"https://a.example.gov/{form}"
    record = json.loads(alarm_page.RECORD_PATH.read_text(encoding="utf-8"))
    assert form not in alarm_page.body(record, log)
    assert form not in "".join(alarm_page.feed_entries(log, record, "https://example.test"))
    assert form not in json.dumps(alarm_daily.update_log(log, [], DAY))


def test_only_new_words_are_called_new():
    before = event(alarm.shift(DAY, -3), d=5, r=5, text="Hearings.")
    rows = corpus(extra=before + event(text=EVENT + " The hearings continue."))
    record, view = alarm_daily.judge(alarm_daily.Statements(rows), DAY)
    public = alarm_daily.public_record(record, view)
    assert "hearings" in {row["word"] for row in record["loud"]} and "hearings" not in json.dumps(public)


def test_a_receipt_whose_address_spells_a_name_is_left_out():
    rows = event(text="The town mourns Quillfeather. Counselors arrived with candles.")
    for row in rows:
        row["url"] = "https://a.example.gov/press-releases/statement-on-death-of-quillfeather"
    record, view = alarm_daily.judge(alarm_daily.Statements(corpus(extra=rows)), DAY)
    public = alarm_daily.public_record(record, view)
    assert public["receipts"] == {"D": [], "R": []} and "quillfeather" not in json.dumps(public)


def test_a_failed_notice_prints_nothing():
    saved, topic = alarm_daily.ops.ntfy, config.env
    printed = io.StringIO()
    try:
        config.env = lambda name, default="": "topic" if name == "NTFY_TOPIC" else topic(name, default)
        alarm_daily.ops.ntfy = lambda *_a, **_k: print("[ntfy-failed]") or {"sent": False}
        with contextlib.redirect_stdout(printed):
            assert alarm_daily._notify("words") is False
    finally:
        alarm_daily.ops.ntfy, config.env = saved, topic
    assert printed.getvalue() == ""


def test_an_alarm_cites_three_offices_of_each_party():
    row = log_with_alarm()["alarms"][0]
    for party in config.COMPOSITE_PARTIES:
        assert len({item["member"] for item in row["receipts"][party]}) == 3
        assert all(item["url"].startswith("https://office") for item in row["receipts"][party])


def test_a_listed_place_is_shown():
    text = "Soldiers entered Ukraine."
    record, view = alarm_daily.judge(alarm_daily.Statements(corpus(extra=event(text=text))), DAY)
    assert "ukraine" in {row["word"] for row in alarm_daily.public_record(record, view)["words"]}


def test_no_listed_place_is_a_common_personal_name():
    assert not alarm_daily.places() & {"jordan", "kenya", "india", "ireland", "french", "chile", "asia", "german", "guam", "france",
                                        "georgia", "chad", "virginia", "austin", "dallas", "houston",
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
    record = json.loads(alarm_page.RECORD_PATH.read_text(encoding="utf-8"))
    plain = status_exports.watchlist_atom(days, [], site_url="https://example.test")
    assert "Event alarm" not in plain
    log = log_with_alarm()
    held = {**log["alarms"][0], "day": "2026-05-01", "status": "held"}
    feed = status_exports.watchlist_atom(days, [], site_url="https://example.test",
                                         alarm=({**log, "alarms": [held, *log["alarms"]]}, record))
    assert feed.count("<entry>") == 1 and f"Event alarm: {DAY}" in feed and record["feed_note"] in feed


def test_the_page_shows_failed_marks_as_failed():
    record = json.loads(alarm_page.RECORD_PATH.read_text(encoding="utf-8"))
    html = alarm_page.body(record, log_with_alarm())
    assert html.count("<td>failed</td>") == sum(not mark["passed"] for mark in record["marks"]) == 1
    assert html.count("<td>passed</td>") == sum(mark["passed"] for mark in record["marks"]) == 7
    assert "What it cannot see" in html and DAY in html and "Member D100" in html


def test_the_site_links_the_page_only_when_on():
    with switched(public=False):
        assert alarm_page.PATH not in site.page("t", "b")
    with switched(public=True):
        assert alarm_page.PATH in site.page("t", "b")
