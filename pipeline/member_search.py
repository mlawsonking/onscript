"""Member search: the facts one result shows, and the part of the search page that shows them.

Dark until FEATURES["member_search"]. `refresh` writes data/derived/member-search.json from the daily run,
inside a skip-and-log wrapper, and `section` renders it from that committed file alone. Every member who has
held a seat since config.STAGE1_EPOCH gets one row with the same fields: name, seats, how many releases we
hold, the date of the newest, and the official site. There is no score, and no order by size.

A release is counted for a member only when its site is listed for that member in the date-effective roster
and is not, on that date, someone else's. That is the rule of the member pages, so the two counts agree.

The roster lists terms from 2001 on. A term that began before then is shown as "before 2001", never with the
date of the term that happened to be running, which is not when the member arrived.
"""
from __future__ import annotations

import html
import json
import re
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import attribution, config, denominators, util

# Not named *METHOD_VERSION: it identifies this file's shape, not an instrument the fingerprint stamps.
REVISION = "member_search@2"
FILENAME = "member-search.json"
NICKNAMES = config.REFERENCE / "member-nicknames.json"
ROSTER_BEGINS = "2001-01-03"
SHOWN_FIRST = 50

_SUFFIX = {"jr", "sr", "ii", "iii", "iv"}
_TWO_WORD_FAMILY = {"leger fernandez"}      # its site name (fernandez.house.gov) does not show the first word
STATES = {
    "AL": "Alabama", "AK": "Alaska", "AS": "American Samoa", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia", "GU": "Guam", "HI": "Hawaii",
    "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky",
    "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan",
    "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska",
    "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "MP": "Northern Mariana Islands", "OH": "Ohio",
    "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "PR": "Puerto Rico", "RI": "Rhode Island",
    "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah",
    "VT": "Vermont", "VI": "Virgin Islands", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}


# --- the facts --------------------------------------------------------------------------------------
def seats(row: dict, as_of: str) -> list[dict]:
    """The seats that had begun by `as_of`, newest first. Terms in a row for the same party, state and
    chamber are one line, whatever the district number did; the line keeps the latest district."""
    out: list[dict] = []
    for iv in sorted(row.get("intervals") or [], key=lambda iv: iv.get("start") or ""):
        if (iv.get("start") or "") > as_of:
            continue
        seat = {"start": iv.get("start"), "end": iv.get("end_exclusive"),
                "party": config.PARTY_NORMALIZE.get((iv.get("party") or "").strip().lower()),
                "state": iv.get("state"), "chamber": (iv.get("chamber") or "").lower(),
                "district": iv.get("district")}
        last = out[-1] if out else None
        # A new Congress convenes up to a week after the old one ends.
        if last and last["end"] and all(last[k] == seat[k] for k in ("party", "state", "chamber")) \
                and 0 <= (date.fromisoformat(seat["start"]) - date.fromisoformat(last["end"])).days <= 7:
            last["end"], last["district"] = seat["end"], seat["district"]
        else:
            out.append(seat)
    return out[::-1]


def family_first(name: str, site: str) -> tuple[str, str]:
    """(family name, given names), folded. The roster gives one display name, so the longest run of closing
    words that is also in the member's own site name is the family name; failing that, the last word."""
    plain = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    words = [w for w in re.findall(r"[a-z'-]+", re.sub(r'"[^"]*"', " ", plain)) if w not in _SUFFIX]
    if not words:
        return "", ""
    host = re.sub(r"[^a-z]", "", attribution._host(site).split(".")[0])
    cut = len(words) - (2 if " ".join(words[-2:]) in _TWO_WORD_FAMILY else 1)
    for i in range(2 if len(words[0]) == 1 else 1, len(words) - 1):
        if len(words[i]) > 1 and re.sub(r"[^a-z]", "", "".join(words[i:])) in host:
            cut = i
            break
    return " ".join(words[cut:]), " ".join(words[:cut])


def _own_site(name: str, site: str) -> bool:
    """Whether an address is the member's own. The roster gives clerk.house.gov for one member's last days; a
    member's own site has a word of the member's name in it, and the shared ones do not."""
    host = attribution._host(site)
    label = re.sub(r"[^a-z]", "", host.split(".")[0])
    plain = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower().replace("'", "")
    return host.endswith((".house.gov", ".senate.gov")) and any(
        w in label for w in re.findall(r"[a-z]+", plain) if len(w) > 2)


def _listed_site(row: dict, as_of: str) -> str:
    listed = [(iv["start"], iv["official_url"]) for iv in row.get("intervals") or []
              if iv.get("official_url") and (iv.get("start") or "") <= as_of]
    return max(listed)[1] if listed else ""


def _credited(bio: str, url: str, day: str, sites: dict) -> bool:
    listed = sites.get(attribution._host(url)) or []
    if not any(owner == bio for _s, _e, owner, _iv in listed):
        return False
    on_day = {owner for start, end, owner, _iv in listed if start <= day < end}
    return not on_day or bio in on_day


def _address(url: str) -> tuple:
    """One address however it is spelled: no scheme, www, doubled or closing slash, case or query order."""
    try:
        parts = urlsplit((url or "").strip())
    except ValueError:
        return ("", (url or "").strip().lower(), ())
    path = re.sub("/+", "/", unquote(parts.path)).rstrip("/").lower()
    query = sorted(q.lower() for q in parts.query.split("&") if q and not q.lower().startswith("utm_"))
    return attribution._host(url), path, tuple(query)


def _headline(url: str, title: str | None) -> tuple | None:
    words = re.sub(r"\W+", " ", (title or "").lower()).strip()
    return (attribution._host(url), words) if words else None


class _Known:
    """The releases already accounted for, by address and by site and headline.

    When a site is rebuilt its releases come round again at new addresses, often under the date of the rebuild
    and without text. On 2026-12-31, 107 addresses without text repeated the headline of a release held from the
    same site up to 64 days away, and each pair read as one release. The next nearest was 127 days away, and
    from there on the pairs were mostly new releases under a headline the office uses again."""
    REPOSTED_WITHIN = 90

    def __init__(self):
        self.addresses, self.dates = set(), {}

    def add(self, url: str, day: str, title: str | None) -> None:
        self.addresses.add(_address(url))
        if _headline(url, title):
            self.dates.setdefault(_headline(url, title), set()).add(day)

    def has(self, url: str, day: str, title: str | None, *, within: int) -> bool:
        return _address(url) in self.addresses or any(
            abs((date.fromisoformat(day) - date.fromisoformat(other)).days) <= within
            for other in self.dates.get(_headline(url, title), ()))


def _addresses_without_text(records, held: _Known, as_of: str, sites: dict) -> Counter:
    """Per member, the releases we hold only as an address: collected with no text, so in no count. A second
    spelling of a release already counted, or already listed here, is not another release."""
    bare, listed = Counter(), _Known()
    for rec in records:
        url, day = (rec.get("url") or "").strip(), (rec.get("date") or "")[:10]
        if not url or (rec.get("text") or "").strip() or len(day) != 10 or day > as_of:
            continue
        title = rec.get("title")
        known = held.has(url, day, title, within=_Known.REPOSTED_WITHIN) or listed.has(url, day, title, within=0)
        listed.add(url, day, title)
        if known:
            continue
        label = rec.get("member") or {}
        bio = label.get("bioguide_id") or label.get("bioguide") or None
        owner = attribution.correct(bio, url, day)
        bio = owner["bioguide"] if owner else bio
        if bio and _credited(bio, url, day, sites):
            bare[bio] += 1
    return bare


def build(statements, records=(), *, as_of: str, roster_table: dict | None = None,
          nicknames: dict | None = None) -> dict:
    """The whole index, from the statements, the raw records and the committed roster. Quotes no text."""
    table = roster_table if roster_table is not None else denominators.load_roster()
    offices, sites = table.get("offices") or {}, attribution.build_index(table)["sites"]
    members = {}
    for bio, row in offices.items():
        held = seats(row, as_of)
        if any((s["end"] or "9999") > config.STAGE1_EPOCH for s in held):
            members[bio] = held
    nicknames = nicknames if nicknames is not None else (util.read_json(NICKNAMES, None) or {}).get("names") or {}
    joint, reprints, known = Counter(), Counter(), _Known()
    count, elsewhere, newest, uncredited, begins = Counter(), Counter(), {}, 0, None
    for s in statements:
        day = s["published_at"]
        known.add(s["url"], day, s.get("title"))      # held with text, counted or not
        if s.get("lane") != 1 or day > as_of:
            continue
        begins = min(begins or day, day)
        bio = (s.get("member") or {}).get("bioguide")
        if bio in members and _credited(bio, s["url"], day, sites):
            count[bio] += 1
            # The two marks the member pages count, read the same way.
            joint[bio] += bool(s.get("joint_group"))
            reprints[bio] += bool(s.get("syndicated"))
            newest[bio] = max(newest.get(bio, ""), day)
        else:
            uncredited += 1
            # Filed under someone else while the site was this member's: "we hold none" would be false.
            for start, end, owner, _iv in sites.get(attribution._host(s["url"])) or []:
                elsewhere[owner] += bool(bio and owner != bio and start <= day < end)
    bare = _addresses_without_text(records, known, as_of, sites)
    rows = []
    for bio, held in members.items():
        site = _listed_site(offices[bio], as_of)
        family, given = family_first(offices[bio].get("name") or "", site)
        begun = [(start, owner) for start, _e, owner, _iv in sites.get(attribution._host(site)) or []
                 if start <= as_of]
        rows.append({
            "id": bio, "name": offices[bio].get("name"), "family": family, "given": given, "seats": held,
            # An address that has passed to a later member is not a link to this one.
            "site": site if _own_site(offices[bio].get("name"), site) and (not begun or max(begun)[1] == bio) else "",
            # None: no site is listed yet, so no release could be credited. That is not a count of zero.
            "held": count[bio] if site else None, "newest": newest.get(bio),
            "joint": joint[bio], "reprints": reprints[bio], "without_text": bare[bio],
            "also": list(nicknames.get(bio) or []),
            **({"elsewhere": elsewhere[bio]} if elsewhere[bio] else {}),
        })
    rows.sort(key=lambda r: (r["family"], r["given"], r["id"]))
    return {"schema_version": 1, "revision": REVISION, "as_of": as_of, "releases_begin": begins,
            "roster_through": denominators.roster_horizon(table), "uncredited": uncredited, "members": rows}


def refresh(statements, records=(), *, as_of: str, out_dir: Path, roster_table: dict | None = None) -> dict:
    """Write the index when something in it other than its date changed."""
    record = build(statements, records, as_of=as_of, roster_table=roster_table)
    if not record["members"]:
        return {"members": 0, "written": False}          # no roster: keep what is there
    path = Path(out_dir) / FILENAME
    try:
        prior = util.read_json(path, None)
    except (OSError, ValueError):
        prior = None                                     # a damaged file is replaced, never kept
    horizon = record["roster_through"] or ""
    # A day that crosses the roster's last day changes what may be said about every seat, so it is written.
    if isinstance(prior, dict) and {**prior, "as_of": as_of} == record \
            and ((prior.get("as_of") or "") > horizon) == (as_of > horizon):
        return {"members": len(record["members"]), "written": False}
    # One member to a line, so a day's change is a small one in the repository's history.
    head = json.dumps({k: v for k, v in record.items() if k != "members"}, ensure_ascii=False)[:-1]
    body = ",\n".join(json.dumps(m, ensure_ascii=False, separators=(",", ":")) for m in record["members"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'{head}, "members": [\n{body}\n]}}\n', encoding="utf-8", newline="\n")
    return {"members": len(record["members"]), "written": True}


# --- the page ---------------------------------------------------------------------------------------
def _packed_seat(seat: dict, as_of: str, horizon: str) -> list:
    """[start, end, party, chamber, state, district]. Start "" is before 2001. End "" is still held, and
    "?" is past the last day the roster can speak for."""
    end = seat["end"] or "9999-12-31"
    return ["" if seat["start"] < ROSTER_BEGINS else seat["start"],
            end if end <= min(as_of, horizon or as_of) else "" if as_of <= horizon else "?",
            seat["party"], seat["chamber"], seat["state"], seat["district"]]


def page_data(index: dict, *, safe_url, written=()) -> dict:
    as_of, horizon = index["as_of"], index["roster_through"] or ""
    pages = set(written)
    return {
        "asOf": as_of, "through": horizon, "epoch": config.STAGE1_EPOCH, "states": STATES,
        "begins": index["releases_begin"] or as_of,
        "rows": [[m["name"], m["family"], [_packed_seat(s, as_of, horizon) for s in m["seats"]], m["held"],
                  m["newest"] or "", safe_url(m["site"]) or "",
                  f"../members/{m['id']}.html" if f"members/{m['id']}.html" in pages else "",
                  m.get("elsewhere", 0), m["joint"], m["reprints"], m["without_text"], m["also"]]
                 for m in index["members"]],
    }


def _long_date(day: str) -> str:
    d = date.fromisoformat(day)
    return f"{d:%B} {d.day}, {d.year}"


STYLE = """<style>
.sfields{display:flex; flex-wrap:wrap; gap:10px 14px; margin:14px 0 4px}
.sfields label,.sfield{display:flex; flex-direction:column; gap:3px; font-size:14px; color:var(--muted)}
.sfields label{flex:1 1 150px; min-width:0}
.sfields label.wide{flex-basis:100%}
.sfields input,.sfields select{width:100%; min-height:44px; padding:9px 10px; font:inherit; font-size:16px;
  border:1px solid var(--faint); border-radius:6px; background:var(--panel); color:var(--ink)}
ul.mfound{list-style:none; margin:8px 0; padding:0}
ul.mfound li{padding:12px 0; border-bottom:1px solid var(--line); overflow-wrap:anywhere}
ul.mfound .mname{font-weight:700}
ul.mfound div{font-size:14.5px; margin-top:2px}
ul.mfound .mlinks a{display:inline-block; padding:6px 16px 6px 0}
.smore{min-height:44px; padding:8px 14px; font:inherit; font-size:15px; border:1px solid var(--faint);
  border-radius:6px; background:var(--panel); color:var(--ink); cursor:pointer}
.smore[hidden]{display:none}
</style>"""

# Matching only: no page, no state. tests/test_member_search.py runs this same text in node.
MATCH_JS = r"""
  function plain(text) {
    return text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
      .replace(/['\u2018\u2019\u02bc\u2032`\u00b4.]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  }
  var WORDS = {
    house: ["house", "representative", "rep", "congressman", "congresswoman"], senate: ["senate", "senator", "sen"],
    D: ["democrat", "democrats", "democratic"], R: ["republican", "republicans"], I: ["independent", "independents"]
  };
  var SMALL = ["of", "the", "from", "for"];
  function prepare(row, states, epoch) {
    var recent = row[2].filter(function (s) { return s[1] === "" || s[1] === "?" || s[1] > epoch; });
    var name = plain(row[0]), family = plain(row[1]), words = name.split(" "), joined = [];
    row[11].forEach(function (other) { words = words.concat(plain(other).split(" ")); });
    row[0].split(" ").concat([row[1]]).forEach(function (part) {
      var solid = plain(part).replace(/ /g, "");
      if (solid && words.indexOf(solid) < 0 && joined.indexOf(solid) < 0) joined.push(solid);
    });
    return {
      row: row, recent: recent, name: name, family: family, words: words, joined: joined,
      places: recent.map(function (s) {
        return { code: (s[4] || "").toLowerCase(), name: plain(states[s[4]] || "") };
      }),
      kinds: recent.reduce(function (all, s) { return all.concat([s[3], s[2]]); }, [])
    };
  }
  function kindOf(token) {
    return Object.keys(WORDS).filter(function (k) { return WORDS[k].indexOf(token) >= 0; });
  }
  // 0 the full name or family name, 1 whole words of the name, 2 the start of name words, 3 a state named in
  // full, a chamber or a party, 4 part of a state's name. A half is added in 3 and 4 when a name was typed
  // and it is not the family name. -1 is no match. Every word typed must fit.
  function quality(m, typed) {
    var q = plain(typed);
    if (!q) return 0;
    if (q === m.name || q === m.family || q.replace(/ /g, "") === m.family.replace(/ /g, "")) return 0;
    var tokens = q.split(" ").filter(function (t) { return SMALL.indexOf(t) < 0; });
    if (!tokens.length) return -1;
    var free = m.words.concat(m.joined), left = [], worst = 1;
    tokens.slice().sort(function (a, b) { return b.length - a.length; }).forEach(function (t) {
      var at = free.indexOf(t);
      if (at < 0) {
        for (var i = 0; i < free.length && at < 0; i++) if (free[i].indexOf(t) === 0) at = i;
        if (at >= 0) worst = Math.max(worst, 2);
      }
      if (at >= 0) free.splice(at, 1); else left.push(t);
    });
    if (!left.length) return worst;
    var named = tokens.filter(function (t) { return left.indexOf(t) < 0; });
    var half = named.length && !named.some(function (t) { return m.family.split(" ").indexOf(t) >= 0; }) ? 0.5 : 0;
    var place = tokens.filter(function (t) {
      if (left.indexOf(t) < 0) return false;
      var exact = kindOf(t);
      if (exact.length) return !exact.some(function (k) { return m.kinds.indexOf(k) >= 0; });
      return !(t.length > 2 && Object.keys(WORDS).some(function (k) {
        return m.kinds.indexOf(k) >= 0 && WORDS[k].some(function (w) { return w.indexOf(t) === 0; });
      }));
    });
    if (!place.length) return 3 + half;
    var best = -1;
    m.places.forEach(function (p) {
      var name = p.name.replace(" of ", " ");
      if (place.join(" ") === p.code || place.join(" ") === name) best = 3;
      else if (best < 0 && place.every(function (t) {
        return t.length > 2 && name.split(" ").some(function (w) { return w.indexOf(t) === 0; });
      })) best = 4;
    });
    return best < 0 ? best : best + half;
  }
  function fits(m, state, chamber, party) {
    return m.recent.some(function (s) {
      return (!state || s[4] === state) && (!chamber || s[3] === chamber) && (!party || s[2] === party);
    });
  }
  // The rows arrive by family name, and that order holds inside each quality.
  function search(members, typed, state, chamber, party) {
    var inside = members.filter(function (m) { return fits(m, state, chamber, party); });
    var found = inside.map(function (m, i) { return { m: m, q: quality(m, typed), i: i }; })
      .filter(function (h) { return h.q >= 0; })
      .sort(function (a, b) { return a.q - b.q || a.i - b.i; }).map(function (h) { return h.m; });
    if (found.length) return { found: found, part: false };
    var tokens = plain(typed).split(" ");
    found = tokens.length < 2 ? [] : inside.filter(function (m) {
      return tokens.indexOf(m.family) >= 0 || (" " + tokens.join(" ") + " ").indexOf(" " + m.family + " ") >= 0;
    });
    return { found: found, part: found.length > 0 };
  }
"""

VIEW_JS = r"""
  var PARTY = { D: "Democrat", R: "Republican", I: "Independent" };
  var MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
  function day(d) { return MONTHS[+d.slice(5, 7) - 1] + " " + (+d.slice(8, 10)) + ", " + d.slice(0, 4); }
  function seatText(s, states, through, latest) {
    var where = states[s[4]] || s[4] || "state not listed";
    if (latest && s[3] === "house" && s[5]) where += " district " + s[5];
    var from = s[0] ? day(s[0]) : "before 2001";
    var when = s[1] === "" ? "in office since " + from
      : s[1] === "?" ? "from " + from + "; our roster stops at " + day(through) + ", so later dates are not confirmed"
      : "from " + from + " to " + day(s[1]);
    return (s[3] === "senate" ? "Senate" : "House") + ", " + where + ", " + (PARTY[s[2]] || "party not listed") + ", " + when;
  }
  function count(n, one, many) { return n.toLocaleString("en-US") + " " + (n === 1 ? one : many); }
  function heldText(r, begins) {
    var held = r[3], since = " dated " + day(begins) + " or later", text;
    if (held === null) return "Our roster lists no official site for this office yet, so we cannot credit any release to it.";
    if (held) {
      text = "We hold " + count(held, "release", "releases") + " with text from this office" + since + ". "
        + (held === 1 ? "It is" : "The newest is") + " dated " + day(r[4]) + ".";
      if (r[8]) text += " " + count(r[8], "is a joint release", "are joint releases") + ".";
      if (r[9]) text += " " + count(r[9], "is a reprint", "are reprints") + ".";
    } else {
      text = (r[7] ? "We credit no releases" + (r[10] ? " with text" : "") + since + " to this office."
        : "We hold no releases " + (r[10] ? "with text " : "") + "from this office" + since + ".")
        + " This search does not cover older ones.";
    }
    if (r[10]) text += " We also hold the " + (r[10] === 1 ? "address of 1 release" : "addresses of " + count(r[10], "", "releases"))
      + " with no text, not counted here.";
    if (r[7]) text += " We also hold " + r[7] + " from its site filed under another member's name, not counted here.";
    return text;
  }
"""

UI_JS = r"""
  var data = JSON.parse(document.getElementById("member-index").textContent);
  var members = data.rows.map(function (r) { return prepare(r, data.states, data.epoch); });
  function get(id) { return document.getElementById(id); }
  var name = get("m-name"), state = get("m-state"), chamber = get("m-chamber"), party = get("m-party");
  var out = get("m-results"), status = get("m-count"), more = get("m-more"), hits = [];
  function add(parent, tag, cls, text) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    el.textContent = text;                       // text, never markup
    parent.appendChild(el);
    return el;
  }
  function show(from, to) {
    hits.slice(from, to).forEach(function (m) {
      var r = m.row, li = document.createElement("li"), former = r[2][0][1] && r[2][0][1] !== "?";
      add(li, "div", "mname", r[0]);
      if (r[11].length) add(li, "div", "muted", "Also listed as " + r[11].join(", "));
      r[2].forEach(function (s, i) {
        add(li, "div", i ? "muted" : "", (i ? "Earlier: " : former ? "Former member: " : "") + seatText(s, data.states, data.through, !i));
      });
      add(li, "div", "", heldText(r, data.begins));
      if (r[5] || r[6]) {
        var links = add(li, "div", "mlinks", "");
        [[r[6], "Member page", ""], [r[5], former ? "Official site while in office" : "Official site", "nofollow noopener"]].forEach(function (l) {
          if (!l[0]) return;
          var a = add(links, "a", "", l[1]);
          a.href = l[0];
          if (l[2]) a.rel = l[2];
          a.setAttribute("aria-label", l[1] + ", " + r[0]);
        });
      }
      li.tabIndex = -1;
      out.appendChild(li);
    });
    more.hidden = to >= hits.length;
    more.textContent = "Show the other " + (hits.length - to);
  }
  function render() {
    var typed = name.value.trim();
    out.textContent = "";
    if (!typed && !state.value && !chamber.value && !party.value) {
      hits = []; more.hidden = true;
      status.textContent = "Type a name, or choose a state, chamber or party. The list has " + members.length + " members.";
      return;
    }
    var result = search(members, typed, state.value, chamber.value, party.value);
    hits = result.found;
    status.textContent = !hits.length ? "No member in our list matches this search."
      : result.part ? "No member in our list matches every word you typed. " + (hits.length === 1 ? "This one shares" : "These " + hits.length + " share") + " the family name."
      : hits.length + (hits.length === 1 ? " member matches" : " members match") + (hits.length > LIMIT ? ". Showing the first " + LIMIT + "." : ".");
    show(0, LIMIT);
  }
  name.addEventListener("input", render);
  [state, chamber, party].forEach(function (el) { el.addEventListener("change", render); });
  more.addEventListener("click", function () {
    var from = out.children.length;
    show(from, hits.length);
    status.textContent = "Showing all " + hits.length + " members that match.";
    out.children[from].focus();
  });
  get("m-app").hidden = false;
  render();
"""


def _select(ident: str, label: str, options) -> str:
    rows = "".join(f'<option value="{html.escape(v)}">{html.escape(t)}</option>' for v, t in options)
    return (f'<label for="{ident}">{label}<select id="{ident}" autocomplete="off">'
            f'<option value="">Any</option>{rows}</select></label>')


def section(index: dict, *, safe_url, written=()) -> str:
    """The Members half of the search page. `written` names the pages this render wrote, so a result links
    to a member page only when there is one."""
    data = page_data(index, safe_url=safe_url, written=written)
    if not data["rows"]:
        raise ValueError("the member index has no rows")
    # "<" is escaped so no name can close the script element.
    payload = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    present = {s[4] for row in data["rows"] for s in row[2]}
    states = [(code, name) for code, name in STATES.items() if code in present]
    uncredited = index["uncredited"]
    extra = (f' Another {uncredited:,} {"release is" if uncredited == 1 else "releases are"} not counted for '
             'anyone, because the site they came from, such as a party leadership site, is not listed for one '
             'member, or was another member\u2019s on that date.') if uncredited else ""
    pages = any(row[6] for row in data["rows"])
    listing = ' The <a href="../members/index.html">members page</a> lists everyone.' if pages else ""
    return f"""{STYLE}
<section aria-labelledby="members">
<h2 id="members">Members</h2>
<p>Find anyone who has held a seat in Congress since {_long_date(config.STAGE1_EPOCH)}, including those who have left.</p>
<noscript><p class="banner">Member search needs scripts, and they are off. Turn them on to find a member.{listing}</p></noscript>
<div id="m-app" hidden>
<p>Results that match the name best come first, then by family name.</p>
<div class="sfields">
<label class="wide" for="m-name">Name<input id="m-name" type="search" autocomplete="off" autocapitalize="off"
 spellcheck="false" aria-describedby="m-count"></label>
{_select("m-state", "State or territory", states)}
{_select("m-chamber", "Chamber", [("house", "House"), ("senate", "Senate")])}
{_select("m-party", "Party", [("D", "Democrat"), ("I", "Independent"), ("R", "Republican")])}
</div>
<p class="muted" id="m-count" role="status"></p>
<ul class="mfound" id="m-results"></ul>
<button type="button" class="smore" id="m-more" hidden>Show the others</button>
</div>
<p class="muted"><small>We count the releases we hold, dated {_long_date(index["releases_begin"] or index["as_of"])}
through {_long_date(index["as_of"])}. The count is of releases with text. It includes joint releases, where the
same or nearly the same text came from more than one office or the offices named each other in the headline, and
reprints of something first published elsewhere. A release can be both. That is not the number an office published. Holding none does not mean an
office published none.{extra} A state, chamber or party matches any seat held since
{_long_date(config.STAGE1_EPOCH)}. Our roster starts in 2001, so a seat that ended before then is not
shown.</small></p>
</section>
<script id="member-index" type="application/json">{payload}</script>
<script>
(function () {{
  var LIMIT = {SHOWN_FIRST};{MATCH_JS}{VIEW_JS}{UI_JS}}})();
</script>
"""
