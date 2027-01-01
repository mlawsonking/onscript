"""Member search: facts only, one rule set for everyone, and nothing at all while the flag is off.

The roster is the committed one (docs/37 rule 2). Statements are built here, on each member's own listed
site. The matching tests run the published script itself in node, which the CI image ships, so what is
tested is what a reader's browser runs.
"""
from __future__ import annotations

import collections
import contextlib
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import attribution, config, denominators, deterministic, member_search as ms, site, util  # noqa: E402

AS_OF = "2026-12-29"
ROSTER = denominators.load_roster()
OFFICES = ROSTER["offices"]
MIKE_COLLINS, SUSAN_COLLINS, GRASSLEY, KILEY = "C001129", "C001035", "G000386", "K000401"
RAUL, ADELITA, RUBIO, TEDFORD = "G000551", "G000606", "R000595", "Mark Tedford"


def rel(bio, day, url=None, lane=1, n=0):
    if url is None:
        url = denominators.active_interval(OFFICES[bio], day)["official_url"].rstrip("/") + f"/news/{day}-{n}"
    return {"lane": lane, "url": url, "published_at": day, "member": {"bioguide": bio}}


def index(statements=(), as_of=AS_OF, roster=None, records=()):
    return ms.build(list(statements), records, as_of=as_of, roster_table=roster or ROSTER)


def by_id(built):
    return {m["id"]: m for m in built["members"]}


INDEX = index([rel(SUSAN_COLLINS, "2026-12-01"), rel(SUSAN_COLLINS, "2026-12-03"), rel(MIKE_COLLINS, "2026-05-05")])


@contextlib.contextmanager
def flag(value: bool):
    saved = config.FEATURES["member_search"]
    config.FEATURES["member_search"] = value
    try:
        yield
    finally:
        config.FEATURES["member_search"] = saved


def node(script: str, value):
    done = subprocess.run(["node", "-e", script + "\nvar IN = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
                           "console.log(JSON.stringify(run(IN)));"],
                          input=json.dumps(value), capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def find(*queries, built=None):
    """[[names found, only part matched]] for (typed, state, chamber, party) queries."""
    data = ms.page_data(built or INDEX, safe_url=site._safe_http_url)
    full = [list(q) + [""] * (4 - len(q)) for q in (([q] if isinstance(q, str) else q) for q in queries)]
    return node(ms.MATCH_JS + """
      function run(x) {
        var members = x.data.rows.map(function (r) { return prepare(r, x.data.states, x.data.epoch); });
        return x.queries.map(function (q) {
          var r = search(members, q[0], q[1], q[2], q[3]);
          return [r.found.map(function (m) { return m.row[0]; }), r.part];
        });
      }""", {"data": data, "queries": full})


def says(bio, built):
    """The lines a result prints."""
    data = ms.page_data(built, safe_url=site._safe_http_url)
    row = data["rows"][[m["id"] for m in built["members"]].index(bio)]
    return node(ms.VIEW_JS + """
      function run(x) {
        return x.row[2].map(function (s, i) { return seatText(s, x.data.states, x.data.through, !i); })
          .concat([heldText(x.row, x.data.begins)]);
      }""", {"row": row, "data": data})


# --- off means off ---------------------------------------------------------------------------------
def test_the_flag_ships_off():
    assert config.FEATURES["member_search"] is False


def _render(built=None) -> tuple[dict, str]:
    with tempfile.TemporaryDirectory() as tmp:
        derived, out = Path(tmp) / "derived", Path(tmp) / "public"
        util.write_json(derived / "days" / "2026-12-28.json", {
            "day": "2026-12-28", "schema_version": 1, "top_synchronized": [],
            "daily_lines": {p: {"composite": "A line.", "generator": "deterministic", "talking_points": []}
                            for p in ("D", "R")}})
        if built is not None:
            util.write_json(derived / ms.FILENAME, built, indent=None)
        saved = (site.DERIVED, site.OUT, config.DERIVED)
        try:
            site.DERIVED, site.OUT, config.DERIVED = derived, out, derived
            with contextlib.redirect_stdout(io.StringIO()):
                site.build_site()
        finally:
            site.DERIVED, site.OUT, config.DERIVED = saved
        clock = re.compile(r"^(status|api|data)/")            # these pages print the time of the render
        return ({p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in out.rglob("*") if p.is_file() and not clock.match(p.relative_to(out).as_posix())},
                (out / "phrases" / "search.html").read_text(encoding="utf-8"))


def test_off_the_site_is_byte_identical_even_when_the_index_exists():
    bare, page = _render()
    assert _render(INDEX)[0] == bare and "member-index" not in page
    with flag(True):
        assert _render()[0] == bare                    # on, with no index yet: the phrase page stands
        assert _render({"members": "broken"})[0] == bare
        on, page = _render(INDEX)
    assert {k for k in on if on[k] != bare.get(k)} == {"phrases/search.html"} and set(on) == set(bare)
    assert 'id="member-index"' in page and 'id="phrase-index"' in page


def test_off_the_daily_run_never_calls_the_builder_and_a_crash_costs_only_the_index():
    raw = [{"url": rel(SUSAN_COLLINS, "2026-12-01")["url"], "title": "t", "text": "A short release.",
            "date": "2026-12-01", "member": {"bioguide_id": SUSAN_COLLINS, "party": "R", "state": "ME", "chamber": "senate"}}]
    calls = []

    def boom(*_a, **_k):
        calls.append(1)
        raise RuntimeError("defect")

    def run():
        with tempfile.TemporaryDirectory() as tmp:
            saved = (config.DERIVED, config.STATE)
            try:
                config.DERIVED, config.STATE = Path(tmp) / "derived", Path(tmp) / "state"
                with contextlib.redirect_stdout(io.StringIO()):
                    deterministic.run(raw, run_id="t", product_day=AS_OF, generated_at="2026-12-30T00:00:00Z")
            finally:
                config.DERIVED, config.STATE = saved
            return sorted(p.relative_to(tmp).as_posix() for p in Path(tmp).rglob("*") if p.is_file())
    saved, ms.refresh = ms.refresh, boom
    try:
        off = run()
        assert calls == [] and not any(ms.FILENAME in p for p in off)
        with flag(True):
            assert run() == off and calls == [1]
    finally:
        ms.refresh = saved
    with flag(True):
        assert set(run()) - set(off) == {f"derived/{ms.FILENAME}"}


# --- the facts -------------------------------------------------------------------------------------
def test_every_row_has_the_same_fields_and_no_figure_but_the_count():
    fields = {"id", "name", "family", "given", "seats", "site", "held", "newest", "joint",
              "reprints", "without_text", "also"}
    for m in INDEX["members"]:
        assert set(m) == fields and m["name"] and m["family"] and m["seats"], m["id"]
    got = {m["id"] for m in INDEX["members"]}
    assert got == {b for b, r in OFFICES.items() if any(
        (iv["end_exclusive"] or "9999") > config.STAGE1_EPOCH and iv["start"] <= AS_OF for iv in r["intervals"])}
    assert [m["family"] for m in INDEX["members"]] == sorted(m["family"] for m in INDEX["members"])


def test_a_release_counts_only_for_the_member_whose_site_it_is_on():
    collins = "https://www.collins.senate.gov/news/x"
    built = index([rel(MIKE_COLLINS, "2026-05-05"), rel(MIKE_COLLINS, "2026-05-06", collins),
                   rel(SUSAN_COLLINS, "2026-05-07"), rel(None, "2026-05-08", "https://www.speaker.gov/a"),
                   rel(SUSAN_COLLINS, "2026-12-30"), rel(SUSAN_COLLINS, "2026-05-09", lane=2)])
    got = by_id(built)
    assert (got[MIKE_COLLINS]["held"], got[MIKE_COLLINS]["newest"]) == (1, "2026-05-05")
    assert (got[SUSAN_COLLINS]["held"], got[SUSAN_COLLINS]["newest"]) == (1, "2026-05-07")   # not the future one
    assert built["uncredited"] == 2 and got[SUSAN_COLLINS]["elsewhere"] == 1


def test_a_site_that_passed_to_a_later_member_is_neither_linked_nor_counted_as_nothing():
    built = index([rel(ADELITA, "2025-02-01", "https://grijalva.house.gov/news/a"), rel(ADELITA, "2026-02-01")])
    got = by_id(built)
    assert got[RAUL]["site"] == "" and got[ADELITA]["site"] and got[ADELITA]["held"] == 1
    assert says(RAUL, built)[-1] == ("We credit no releases dated Feb 1, 2025 or later to this office. This search does "
                                     "not cover older ones. We also hold 1 from its site filed under another member's name, "
                                     "not counted here.")


def test_what_a_result_says_about_the_count():
    assert says(SUSAN_COLLINS, INDEX)[-1] == "We hold 2 releases with text from this office dated May 5, 2026 or later. The newest is dated Dec 3, 2026."
    assert says(MIKE_COLLINS, INDEX)[-1] == "We hold 1 release with text from this office dated May 5, 2026 or later. It is dated May 5, 2026."
    # The archive has older releases that this search does not read, so a zero always carries its dates.
    assert says(RUBIO, INDEX)[-1] == ("We hold no releases from this office dated May 5, 2026 or later. "
                                      "This search does not cover older ones.")
    unlisted = next(m for m in INDEX["members"] if m["name"] == TEDFORD)
    assert unlisted["held"] is None
    assert says(unlisted["id"], INDEX)[-1].startswith("Our roster lists no official site for this office yet")


def test_joint_releases_and_reprints_are_named_and_counted_as_the_member_pages_count_them():
    rows = [rel(SUSAN_COLLINS, "2026-12-01", n=i) for i in range(4)]
    rows[0]["joint_group"], rows[1]["joint_group"], rows[1]["syndicated"] = "jg:1", "jg:2", True
    built = index(rows)
    row = by_id(built)[SUSAN_COLLINS]
    assert (row["held"], row["joint"], row["reprints"]) == (4, 2, 1)
    assert says(SUSAN_COLLINS, built)[-1].endswith("2 are joint releases. 1 is a reprint.")
    assert "It includes joint releases" in ms.section(built, safe_url=site._safe_http_url)


def test_an_address_held_without_text_is_said_and_not_counted():
    day = "2026-12-02"
    shown = rel(SUSAN_COLLINS, "2026-12-01")

    def raw(url, text="", bio=SUSAN_COLLINS, date=day):
        return {"url": url, "text": text, "date": date, "member": {"bioguide_id": bio}}
    base = "https://www.collins.senate.gov/news/"
    records = [raw(base + "a"), raw(base + "a"), raw(base + "b", None), raw(base + "c", "Words."), raw(shown["url"]),
               raw(base + "later", date="2026-12-31"), raw("https://www.speaker.gov/x"),
               raw(base + "d", bio=MIKE_COLLINS)]                    # upstream's wrong Collins is put right
    built = index([shown], records=records)
    got = by_id(built)
    assert (got[SUSAN_COLLINS]["held"], got[SUSAN_COLLINS]["without_text"], got[MIKE_COLLINS]["without_text"]) == (1, 3, 0)
    assert says(SUSAN_COLLINS, built)[-1].endswith("We also hold the addresses of 3 releases with no text, not counted here.")
    none = index(records=[raw(base + "a")], as_of=AS_OF)
    assert says(SUSAN_COLLINS, none)[-1].startswith("We hold no releases with text from this office dated ")


def test_a_second_spelling_of_a_release_is_not_another_release():
    site_of, day = "https://www.collins.senate.gov", "2026-12-02"
    counted = rel(SUSAN_COLLINS, day)
    counted.update(url=site_of + "/News/One?b=2&a=1", title="Collins Opens a Clinic")

    def bare(url, title="", date=day):
        return {"url": url, "text": "", "title": title, "date": date, "member": {"bioguide_id": SUSAN_COLLINS}}

    def number(*records):
        return by_id(index([counted], records=records))[SUSAN_COLLINS]["without_text"]
    for same in ("http://collins.senate.gov/news/one/?A=1&B=2", site_of + "/news//one?a=1&b=2&utm_source=x"):
        assert number(bare(same)) == 0, same
    assert number(bare(site_of + "/other", "Collins opens a clinic.")) == 0      # same site, date and headline
    assert number(bare(site_of + "/other", "Collins opens a clinic", "2026-10-01")) == 0       # posted again
    assert number(bare(site_of + "/other", "Collins opens a clinic", "2026-08-01")) == 1       # used again
    assert number(bare(site_of + "/other", "Another headline")) == 1
    assert number(bare(site_of + "/news/one?a=1&b=3")) == 1
    assert number(bare(site_of + "/x"), bare(site_of + "/y")) == 2               # no headline matches nothing
    assert number(bare(site_of + "/x"), bare("http://collins.senate.gov/X/")) == 1
    counted["lane"] = 2                                                          # held with text, not counted
    assert number(bare("http://collins.senate.gov/news/one?a=1&b=2")) == 0


def test_a_site_is_linked_only_when_it_is_the_members_own():
    assert OFFICES["W000823"]["intervals"][-1]["official_url"] == "https://clerk.house.gov"
    sites = {m["name"]: m["site"] for m in INDEX["members"]}
    assert {n for n, s in sites.items() if not s} == {
        "Michael Waltz", "Ra\u00fal M. Grijalva", TEDFORD}
    assert not any(shared in s for s in sites.values() for shared in ("clerk.", "www.house.gov", "www.senate.gov"))
    assert not ms._own_site("New Member", "https://example.com/member") and not ms._own_site("Al Green", "")


def test_other_names_come_from_the_named_sources_under_one_rule():
    table = json.loads(ms.NICKNAMES.read_text(encoding="utf-8"))
    assert table["revision"] == ROSTER["provenance"]["revision"], \
        "the roster moved: run scripts/build_member_nicknames.py again"
    # Initials came from pages read for some members and not for all, so none are used for anyone.
    assert set(table["names"]) <= set(OFFICES)
    assert not [n for names in table["names"].values() for n in names if n.isupper() and "." not in n]
    assert find("AOC", "MGP", "LBR") == [[[], False]] * 3
    got = find("Bernie Sanders", "Chuck Schumer", "Bernie", "Jim Clyburn", "Hal Rogers", "Dave McCormick")
    assert [g[0][0] for g in got] == ["Bernard Sanders", "Charles E. Schumer", "Bernie Moreno",
                                      "James E. Clyburn", "Harold Rogers", "David McCormick"]
    assert got[2][0][:2] == ["Bernie Moreno", "Bernard Sanders"] and not any(part for _f, part in got)


def test_a_damaged_index_repairs_itself():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / ms.FILENAME
        ms.refresh([], as_of=AS_OF, out_dir=Path(tmp), roster_table=ROSTER)
        good = path.read_bytes()
        for bad in (good[:5000], b"", b"\xff\xfe\x00", b"[]"):
            path.write_bytes(bad)
            assert ms.refresh([], as_of=AS_OF, out_dir=Path(tmp), roster_table=ROSTER)["written"]
            assert path.read_bytes() == good


def test_with_scripts_off_nothing_absent_is_mentioned():
    page = ms.section(INDEX, safe_url=site._safe_http_url)
    assert re.search(r"<noscript>.*?</noscript>", page).group(0) == (
        '<noscript><p class="banner">Member search needs scripts, and they are off. Turn them on to find a member.</p></noscript>')
    assert '<div id="m-app" hidden>' in page and 'get("m-app").hidden = false' in page
    still = re.sub(r'(?s)<div id="m-app" hidden>.*?\n</div>\n(?=<p class="muted"><small>)|<script.*?</script>|<style.*?</style>', "", page)
    assert "<input" not in still and "<select" not in still and " list " not in still


def test_dates_in_office():
    # The roster's earliest terms were already running, so their start is not when the member arrived.
    assert says(GRASSLEY, INDEX)[0] == "Senate, Iowa, Republican, in office since before 2001"
    assert says(RUBIO, INDEX)[0] == "Senate, Florida, Republican, from Jan 5, 2011 to Jan 20, 2025"
    assert says(KILEY, INDEX)[:2] == [
        "House, California district 3, Independent, in office since Mar 9, 2026",
        "House, California, Republican, from Jan 3, 2023 to Mar 9, 2026"]


def test_past_the_last_day_of_the_roster_nobody_is_called_in_office():
    built = index(as_of="2027-01-05")
    assert "in office" not in " ".join(says(GRASSLEY, built)) and "our roster stops at Jan 2, 2027" in says(GRASSLEY, built)[0]
    assert says(RUBIO, built)[0].endswith("to Jan 20, 2025")


def test_a_new_congress_brings_its_members_with_no_releases():
    table = json.loads(json.dumps(ROSTER))
    table["provenance"].pop("valid_through", None)
    table["provenance"]["retrieved_at"] = "2027-01-04T00:00:00Z"
    for row in table["offices"].values():
        last = max(row["intervals"], key=lambda iv: iv["start"])
        if last["chamber"] == "House" and last["end_exclusive"] == "2027-01-03":
            row["intervals"].append({**last, "start": "2027-01-03", "end_exclusive": "2029-01-03"})
    table["offices"]["Z000999"] = {"name": "New Member", "intervals": [{
        "chamber": "House", "district": 1, "start": "2027-01-03", "end_exclusive": "2029-01-03", "party": "Democrat",
        "official_url": "https://newmember.house.gov", "state": "OH", "voting_status": "voting"}]}
    built = index(as_of="2027-01-05", roster=table)
    assert says("Z000999", built) == ["House, Ohio district 1, Democrat, in office since Jan 3, 2027",
                                      "We hold no releases from this office dated Jan 5, 2027 or later. "
                                      "This search does not cover older ones."]
    assert "Z000999" not in by_id(index(as_of="2027-01-02", roster=table))


def test_swapping_the_party_labels_changes_only_the_labels():
    swap = {"Democrat": "Republican", "Republican": "Democrat"}
    table = json.loads(json.dumps(ROSTER))
    for row in table["offices"].values():
        for iv in row["intervals"]:
            iv["party"] = swap.get(iv["party"], iv["party"])
    other = index([rel(SUSAN_COLLINS, "2026-12-01"), rel(SUSAN_COLLINS, "2026-12-03"), rel(MIKE_COLLINS, "2026-05-05")],
                  roster=table)
    for m in other["members"]:
        for s in m["seats"]:
            s["party"] = {"D": "R", "R": "D"}.get(s["party"], s["party"])
    assert other == INDEX


# --- finding a member ------------------------------------------------------------------------------
def test_every_member_is_found_by_full_name_and_by_family_name():
    names = [m["name"] for m in INDEX["members"]]
    full = find(*names)
    family = find(*[m["family"] for m in INDEX["members"]])
    for m, (a, part_a), (b, part_b) in zip(INDEX["members"], full, family):
        assert a[0] == m["name"] and m["name"] in b and not part_a and not part_b, m["name"]


def test_every_same_surname_group_comes_back_whole_and_told_apart():
    groups = collections.defaultdict(list)
    for m in INDEX["members"]:
        groups[m["family"]].append(m)
    groups = {f: g for f, g in groups.items() if len(g) > 1}
    assert len(groups) >= 30 and {"collins", "kennedy", "scott", "smith", "johnson"} <= set(groups)
    for (family, group), (found, _part) in zip(groups.items(), find(*groups)):
        assert found[:len(group)] == [m["name"] for m in group], family       # by given name, nothing else first
        assert len({(m["name"], m["seats"][0]["state"], m["seats"][0]["chamber"]) for m in group}) == len(group)


def test_match_quality_then_family_name():
    scott, tim, rep_scott, virginia, schumer, accents, hyphen, solid, initials, nobody = find(
        "scott", "tim sc", "rep. scott", "virginia", "chuck schumer", "lujan", "ocasio cortez", "vanhollen", "jd vance", "zebra")
    assert scott[0][:5] == ["Austin Scott", "David Scott", "Rick Scott", 'Robert C. "Bobby" Scott', "Tim Scott"]
    assert "Scott Perry" in scott[0][5:]
    assert tim[0][0] == "Tim Scott"                     # then William Timmons, also of South Carolina
    assert rep_scott[0][:3] == ["Austin Scott", "David Scott", 'Robert C. "Bobby" Scott'] and "Rick Scott" not in rep_scott[0]
    assert virginia[0][0] == "Virginia Foxx" and "Tim Kaine" in virginia[0]
    assert virginia[0].index("Tim Kaine") < virginia[0].index("Shelley Moore Capito")       # then West Virginia
    assert schumer == [["Charles E. Schumer"], False]
    assert find("zebulon schumer") == [[["Charles E. Schumer"], True]]      # said to be a part match
    assert accents[0] == ["Ben Ray Luj\u00e1n"] and hyphen[0] == ["Alexandria Ocasio-Cortez"]
    assert solid[0] == ["Chris Van Hollen"] and initials[0] == ["J.D. Vance"] and nobody == [[], False]


def test_state_chamber_and_party_from_the_lists_or_typed():
    lists, typed, rep, was_r, was_i = find(("", "ME", "senate", "R"), "maine senator republican", "rep collins",
                                           ("kiley", "", "", "R"), ("kiley", "", "", "I"))
    assert lists[0] == typed[0] == ["Susan M. Collins"] and rep[0] == ["Mike Collins"]
    assert was_r[0] == was_i[0] == ["Kevin Kiley"]      # any seat held in the window, and the result shows both


# --- the page --------------------------------------------------------------------------------------
def test_a_name_or_address_from_the_index_cannot_become_markup():
    built = json.loads(json.dumps(INDEX))
    built["members"][0].update(name="</script><img src=x onerror=1>", site="javascript:alert(1)")
    page = ms.section(built, safe_url=site._safe_http_url)
    assert "</script><img" not in page and "javascript:" not in page
    assert "innerHTML" not in page and "insertAdjacent" not in page


def test_what_is_typed_goes_nowhere():
    page = site.phrase_search_body(site.phrase_search_index()[:5], ms.section(INDEX, safe_url=site._safe_http_url))
    scripts = "".join(re.findall(r"(?s)<script>(.*?)</script>", page))
    for way_out in ("fetch", "XMLHttp", "sendBeacon", "WebSocket", "Storage", "cookie", "location", "history.",
                    "pushState", "replaceState", "console.", "new Image", "window.va", "track("):
        assert way_out not in scripts, way_out
    assert "<form" not in page
    for control in re.findall(r"<(?:input|select)\b[^>]*>", page):
        assert 'autocomplete="off"' in control, control
        assert f'for="{re.search(chr(105) + "d=" + chr(34) + "([^" + chr(34) + "]+)", control).group(1)}"' in page


def test_a_member_page_is_linked_only_when_this_render_wrote_it():
    pages = [f"members/{GRASSLEY}.html", "members/index.html"]
    with_page = ms.page_data(INDEX, safe_url=site._safe_http_url, written=pages)
    assert [r[0] for r in with_page["rows"] if r[6]] == ["Chuck Grassley"]
    assert not any(r[6] for r in ms.page_data(INDEX, safe_url=site._safe_http_url)["rows"])
    assert "members/index.html" not in ms.section(INDEX, safe_url=site._safe_http_url)


def test_public_words_are_plain_and_make_no_ranking():
    page = ms.section(INDEX, safe_url=site._safe_http_url)
    words = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", page) + ms.VIEW_JS + ms.UI_JS
    assert "\u2014" not in words and "&mdash;" not in words
    assert not re.search(r"(?i)\b(rank|score|top|most|least|best-known|loyal)\b", re.sub(r"<[^>]+>", " ", words))
    assert "Holding none does not mean an" in page and "<noscript>" in page


def test_the_file_is_rewritten_only_when_a_fact_changed():
    with tempfile.TemporaryDirectory() as tmp:
        go = lambda st, day: ms.refresh(st, as_of=day, out_dir=Path(tmp), roster_table=ROSTER)["written"]  # noqa: E731
        first = [rel(SUSAN_COLLINS, "2026-12-01")]
        assert go(first, "2026-12-05") and not go(first, "2026-12-06")
        assert json.loads((Path(tmp) / ms.FILENAME).read_text(encoding="utf-8"))["as_of"] == "2026-12-05"
        assert go(first + [rel(SUSAN_COLLINS, "2026-12-06")], "2026-12-06")
        assert go(first + [rel(SUSAN_COLLINS, "2026-12-06")], "2027-01-03")      # past the roster's last day
