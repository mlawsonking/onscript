"""OnScript static-site generator (§8).

Reads the committed derived JSON in ``data/derived/`` and writes a plain,
fast, newspaper-style static site to ``site/public/``. Pure Python stdlib:
no Node, no build step, no client JS framework, no third-party requests.
Every page is self-contained HTML with one inline stylesheet and inline SVG,
plus one deferred SAME-ORIGIN script the host serves for cookieless aggregate
visit counting (S67-4; disclosed in the footer and on About).
Vercel serves ``site/public/`` as static files.

Design tenets honored here (gameplan §8 / design tenets):
  * newspaper-plain, muted palette, system fonts, no CDNs and no web fonts.
  * the "receipts strip" (member count + verbatim quote + topic) under every
    composite claim is the visual signature.
  * neutrality is armor: the Methodology page shows the nightly symmetry audit
    and the live prompt text verbatim.
  * honesty: dry-run / degraded / quiet / fallback output is labeled as such,
    never dressed up as production.

Run:  python pipeline/site.py
"""
from __future__ import annotations

import html
import json
import re
import shutil
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Make ``from pipeline import config`` work when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import (alarm_page, boilerplate, build, config, contracts, corrections, denominators, distill, earlier_use,
                      eligibility, extract, nomenclature, office_gaps, privacy,
                      public_strings, roster, status_exports, surges, util, verify, votes_page)  # noqa: E402
from pipeline.phrase_window import public_phrase_window  # noqa: E402

# Windows console: emit UTF-8 (member text contains curly quotes, accents).
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except Exception:
    pass


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
DERIVED = config.DERIVED
OUT = config.REPO_ROOT / "site" / "public"
FAVICON_SOURCE = config.REPO_ROOT / "site" / "brand" / "avatar-brand.png"
SBOM_SOURCE = config.REPO_ROOT / "sbom.spdx.json"
PROMPTS_DIR = config.REPO_ROOT / "pipeline" / "prompts"
ROSTER_FILE = config.REFERENCE / "roster.json"
TAXONOMY_FILE = config.TAXONOMY_FILE
CORRECTIONS_FILE = config.REFERENCE / "corrections.json"  # operator-appended; corrections are public posts

PARTY_NAME = {"D": "Democrats", "R": "Republicans", "I": "Independents"}
SITE_AUTHOR = "OnScript"
CLAIM_BINDING_FIX_DATE = "2026-07-23"
PARTY_LONG = {
    "D": "Democratic members of Congress",
    "R": "Republican members of Congress",
    "I": "Independent members of Congress",
}


# ---------------------------------------------------------------------------
# Small robust IO helpers
# ---------------------------------------------------------------------------
def _load_json(path: Path):
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except Exception:
        return ""


def esc(value) -> str:
    """HTML-escape any value (never inject raw member/JSON text)."""
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def _num(value, default=0):
    try:
        if value is None:
            return default
        return value
    except Exception:
        return default


def _pct(value) -> str:
    try:
        return f"{float(value):.1f}%"
    except Exception:
        return "—"


# ---------------------------------------------------------------------------
# Reference data (loaded once)
# ---------------------------------------------------------------------------
def _load_roster() -> dict:
    """The roster, or an empty map that says so out loud.

    docs/39 M1. This was `_load_json(ROSTER_FILE) or {}`, which turned an absent roster into a
    silent empty dict, and member_name() then rendered "member name unavailable" on 553 of 627
    phrase pages. The absence is real and specific: roster.json is gitignored, RUN A and RUN B
    restore it from the state asset, and RUN C used to re-render the whole site on a bare
    checkout without that restore, committing its nameless output over RUN B's correct pages.
    allow_build=False is deliberate: rebuilding from the raw mirror inside a render is both slow
    and a way to persist an empty roster (roster.py writes whatever it builds), so a render that
    has no roster says so and continues rather than manufacturing one."""
    loaded = roster.load(allow_build=False)
    if not loaded:
        print(f"[site] ROSTER EMPTY: {ROSTER_FILE} is missing or unreadable. Every member name "
              f"will render as 'member name unavailable' and no office will be named. If this is "
              f"a render job, it is missing the state-asset restore step.", file=sys.stderr)
    return loaded


ROSTER = _load_roster()
TAXONOMY = _load_json(TAXONOMY_FILE) or {}
CORRECTIONS = corrections.load(CORRECTIONS_FILE)
PHRASE_EVIDENCE = _load_json(DERIVED / "phrase-evidence.json") or {"phrases": {}}
# S67-6. {slug: one raw spelling of the normalized key, as published}. Absent until the builder that
# owns it has run in production, and every read below degrades to showing only the normalized key,
# which is exactly what the site shows today.
PHRASE_SURFACES = (_load_json(DERIVED / "phrase-surfaces.json") or {}).get("surfaces") or {}
TOPIC_LABEL = {t.get("id"): t.get("label", t.get("id")) for t in TAXONOMY.get("topics", [])}


def member_name(bioguide, fallback_name=None, *, include_suffix: bool = True) -> str:
    """Resolve a bioguide id to a display name without ever presenting an id as a name."""
    entry = ROSTER.get(bioguide) if isinstance(ROSTER, dict) else None
    name = None
    state = party = None
    if isinstance(entry, dict):
        name = entry.get("name")
        state, party = entry.get("state"), entry.get("party")
    if not name and fallback_name and not re.fullmatch(r"[A-Z]\d{6}", str(fallback_name)):
        name = fallback_name
    if name:
        suffix = ""
        if include_suffix and party and state:
            suffix = f" ({esc(party)}-{esc(state)})"
        elif include_suffix and state:
            suffix = f" ({esc(state)})"
        return f"{esc(name)}{suffix}"
    if not bioguide:
        return "—"
    return "member name unavailable"


_BIOGUIDE = re.compile(r"[A-Z]\d{6}")


def cited_member_name(cite: dict) -> str:
    """A receipt's stored member label, escaped, through member_name when it is a raw bioguide.

    The day record stores a name resolved at assembly, and stores the id when the roster of that run
    did not hold the member yet: 2026-09-30 R published "G000608 (R-SC)" as a senator's name."""
    member = str(cite.get("member") or "").strip()
    return member_name(member, include_suffix=False) if _BIOGUIDE.fullmatch(member) else esc(member)


def topic_label(topic_id) -> str:
    return esc(TOPIC_LABEL.get(topic_id, topic_id))


# ---------------------------------------------------------------------------
# Shared stylesheet + page shell
# ---------------------------------------------------------------------------
CSS = """
:root{
  --ink:#1a1a1a; --muted:#5a5a5a; --faint:#707070; --line:#e2e2e2;
  --bg:#fbfbf9; --panel:#ffffff; --accent:#333;
  --blue:#2b4c7e; --blue-bg:#eef2f8; --blue-line:#c7d6ea;
  --red:#8a2f2f; --red-bg:#f8eeee; --red-line:#e6cccc;
  --warn-bg:#fff6e0; --warn-line:#e8cf8a; --warn-ink:#6b4e00;
  /* S67-5. Values that used to be written inline at their one use site. They are named here so the
     dark block can move them; a literal left in a rule is a rule that only has a light theme. */
  --rowhover:#faf9f6; --code-bg:#f6f5f1; --code-ink:#2a2a2a;
  --neutral-bg:#eeeeee; --neutral-ink:#555555;
  --mark-bg:#fff2ab; --ok:#1a7f37; --ok-line:#b7e0c0; --no-line:#e6b8b8;
  --grid:#ececec; --axis:#cccccc; --axistext:#8a8a8a;
}
/* S67-5. A dark reader gets the same instrument, not a second design: the type, the density and the
   two party hues survive; only the surfaces they sit on invert. Blue and red are LIGHTENED rather
   than reused, because #2b4c7e on a near-black panel is a smudge and the party cue is load-bearing
   (Article IV: neither party may be the more legible one). Contrast is checked in
   tests/test_s67_dark_theme.py rather than eyeballed. */
@media (prefers-color-scheme: dark){
  :root{
    --ink:#e8e6e1; --muted:#a6a29b; --faint:#8e8a84; --line:#33322f;
    --bg:#14140f; --panel:#1c1c18; --accent:#d8d5cf;
    --blue:#8fb4e8; --blue-bg:#1b2534; --blue-line:#33507d;
    --red:#e79b9b; --red-bg:#301d1d; --red-line:#7d3d3d;
    --warn-bg:#2e2513; --warn-line:#6b5620; --warn-ink:#f0d99a;
    --rowhover:#22221d; --code-bg:#20201b; --code-ink:#d6d3cd;
    --neutral-bg:#2a2a25; --neutral-ink:#b3afa8;
    --mark-bg:#6a5a12; --ok:#7fca94; --ok-line:#2f5c3b; --no-line:#7a4141;
    --grid:#2c2c27; --axis:#4a4944; --axistext:#8e8a84;
  }
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
.skip-link{position:absolute; left:12px; top:8px; z-index:10; padding:8px 12px; background:var(--panel);
  color:var(--ink); border:2px solid var(--ink); transform:translateY(-150%)}
.skip-link:focus{transform:translateY(0)}
body{
  margin:0; background:var(--bg); color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  line-height:1.6; font-size:17px;
}
.wrap{max-width:1000px; margin:0 auto; padding:0 20px 80px}
a{color:var(--blue); text-decoration:none}
a:hover{text-decoration:underline}
header.site{border-bottom:2px solid var(--ink); margin-bottom:8px; padding:22px 0 12px}
header.site .brand{font-size:30px; font-weight:800; letter-spacing:-0.02em; color:var(--ink)}
header.site .brand a{color:var(--ink)}
header.site .tag{color:var(--muted); font-size:15px; margin-top:2px; font-style:italic}
nav.top{display:flex; flex-wrap:wrap; gap:16px; padding:10px 0; border-bottom:1px solid var(--line);
  margin-bottom:26px; font-size:15px}
nav.top a{color:var(--muted)}
nav.top a:hover{color:var(--ink)}
h1{font-size:26px; line-height:1.25; margin:26px 0 6px; letter-spacing:-0.01em}
h2{font-size:20px; margin:34px 0 10px; padding-bottom:5px; border-bottom:1px solid var(--line)}
h3{font-size:17px; margin:22px 0 8px}
p{margin:10px 0}
.subhead{color:var(--muted); font-size:15px; margin-top:0}
.mono,code,.sha{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}
.sha{font-size:12px; color:var(--faint); word-break:break-all}
.muted{color:var(--muted)}
.faint{color:var(--faint)}
small{font-size:13px}

.banner{border:1px solid var(--warn-line); background:var(--warn-bg); color:var(--warn-ink);
  border-radius:6px; padding:10px 14px; margin:16px 0; font-size:14.5px}
.banner strong{color:var(--warn-ink)}

.lines{display:grid; grid-template-columns:1fr 1fr; gap:18px; margin:18px 0 8px}
@media(max-width:720px){.lines{grid-template-columns:1fr}}
.line{border:1px solid var(--line); border-radius:8px; background:var(--panel); padding:16px 18px}
.line.D{border-top:4px solid var(--blue)}
.line.R{border-top:4px solid var(--red)}
.line .who{font-weight:700; font-size:15px; text-transform:uppercase; letter-spacing:.04em}
.line.D .who{color:var(--blue)}
.line.R .who{color:var(--red)}
.line .composite{margin:8px 0 0; font-size:17px; line-height:1.55}
.line .cnote{margin:8px 0 0; font-size:12.5px; color:var(--faint); font-style:italic}
.line .nocite{margin:12px 0 0; font-size:13px; color:var(--faint)}
.line .metaflags{margin-top:8px; font-size:12.5px; color:var(--faint)}

.duet{margin:18px 0 26px; padding:14px; border:1px solid var(--line); border-radius:8px}
.duet-head{margin-bottom:10px; padding-bottom:8px; border-bottom:1px dashed var(--line)}
/* The phrase is code-computed, so it is set in the UI's own voice (mono, unquoted) and never in
   quotation marks — typographic quotes here would read as "a member said this". */
.duet-phrase{font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-weight:700; color:var(--ink)}
.duet .line{padding:0}
.duet .rlabel{margin-bottom:8px}
.receipts{margin-top:14px; padding-top:12px; border-top:1px dashed var(--line)}
.receipts .rlabel{font-size:11.5px; text-transform:uppercase; letter-spacing:.08em; color:var(--faint); margin-bottom:8px}
.receipt{margin:0 0 12px; padding-left:12px; border-left:3px solid var(--line)}
.line.D .receipt{border-left-color:var(--blue-line)}
.line.R .receipt{border-left-color:var(--red-line)}
.receipt .rhead{font-size:13px; color:var(--muted); margin-bottom:2px}
.receipt .rcount{font-weight:700; color:var(--ink)}
.receipt .quote{font-size:14.5px; color:var(--ink)}
.receipt .quote:before{content:"\\201C"} .receipt .quote:after{content:"\\201D"}
.receipt .rtopics{font-size:12px; color:var(--faint); margin-top:2px}
.receipt ul.cites{list-style:none; margin:6px 0 0; padding:0; font-size:12.5px}
.receipt ul.cites li{margin:8px 0 0; color:var(--ink)}
.receipt ul.cites li:first-child{margin-top:4px}
.receipt .citemeta{font-size:12px; color:var(--muted); margin-top:2px}
.receipt .rmore{font-size:11.5px; color:var(--faint); margin-top:6px}
.receipt .claim-correction{margin:7px 0; padding:7px 9px; border:1px solid var(--warn-line);
  background:var(--warn-bg); color:var(--warn-ink); font-size:12px}
.receipt ul.cites a{color:var(--blue)}
.receipt .quote mark.keyspan{background:var(--mark-bg); color:inherit; padding:0 1px; border-radius:2px}
.receipt .rtests{margin:5px 0 2px; display:flex; flex-wrap:wrap; gap:5px}
.tchip{display:inline-block; font-size:10.5px; font-weight:600; padding:0 6px; border-radius:9px;
       border:1px solid var(--line); white-space:nowrap; line-height:1.7}
.tchip.ok{color:var(--ok); border-color:var(--ok-line)}
.tchip.no{color:var(--red); border-color:var(--no-line)}
.tchip.info{color:var(--muted)}

.scroll{overflow-x:auto; -webkit-overflow-scrolling:touch}
table{border-collapse:collapse; width:100%; font-size:14.5px}
th,td{text-align:left; padding:8px 10px; border-bottom:1px solid var(--line); vertical-align:middle}
th{font-size:12px; text-transform:uppercase; letter-spacing:.04em; color:var(--faint); font-weight:600; white-space:nowrap}
td.num,th.num{text-align:right; font-variant-numeric:tabular-nums}
tr:hover td{background:var(--rowhover)}
.pill{display:inline-block; font-size:11px; font-weight:700; padding:1px 7px; border-radius:10px; line-height:1.5}
.pill.D{background:var(--blue-bg); color:var(--blue)}
.pill.R{background:var(--red-bg); color:var(--red)}
.pill.I{background:var(--neutral-bg); color:var(--neutral-ink)}
.nomtag{display:inline-block; font-size:10.5px; font-weight:600; padding:0 6px; margin-left:6px;
        border:1px solid var(--line); border-radius:9px; color:var(--muted); background:var(--panel);
        white-space:nowrap; vertical-align:1px; cursor:help}
.spark{display:block}
.pcols{display:flex; gap:20px; flex-wrap:wrap}
.pcol{flex:1 1 300px; min-width:0}
.pcol h3{font-size:14px; margin:0 0 6px; font-weight:600}
ol.pcol-list{list-style:none; margin:0; padding:0; font-size:14px}
ol.pcol-list li{padding:6px 0; border-bottom:1px solid var(--line); display:flex; flex-wrap:wrap; align-items:baseline; gap:6px}
.pcount{display:inline-block; min-width:24px; font-weight:700; font-variant-numeric:tabular-nums}

.nav-pn{display:flex; justify-content:space-between; gap:12px; margin:26px 0; font-size:15px}
ul.daylist{list-style:none; margin:0 0 22px; padding:0; display:grid;
  grid-template-columns:repeat(auto-fill, minmax(190px, 1fr)); gap:2px 16px; font-size:14.5px}
ul.daylist li{padding:5px 0; border-bottom:1px solid var(--line)}
.chartbox{border:1px solid var(--line); border-radius:8px; background:var(--panel); padding:12px; margin:16px 0}
.legend{font-size:13px; color:var(--muted); margin:6px 0 0}
.legend .sw{display:inline-block; width:22px; height:0; border-top:3px solid; vertical-align:middle; margin-right:5px}

.kv{display:grid; grid-template-columns:auto 1fr; gap:4px 16px; font-size:14.5px; margin:10px 0}
.kv dt{color:var(--faint)}
.kv dd{margin:0}
@media(max-width:520px){.kv{grid-template-columns:1fr; gap:0}.kv dd{margin-bottom:8px}}

pre.prompt{white-space:pre-wrap; word-wrap:break-word; background:var(--code-bg); border:1px solid var(--line);
  border-radius:6px; padding:12px 14px; font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  font-size:13px; line-height:1.5; color:var(--code-ink); overflow-x:auto}
.promptmeta{font-size:12.5px; color:var(--faint); margin:4px 0 2px}

ul.tight{margin:8px 0; padding-left:22px}
ul.tight li{margin:3px 0}

/* S67-7a. The essays surface. Same shell, same density, no second design language. */
ul.elabels{list-style:none; margin:12px 0 18px; padding:10px 14px; border:1px solid var(--line);
  border-radius:8px; background:var(--panel); font-size:13.5px}
ul.elabels li{margin:3px 0}
ul.elist{list-style:none; margin:18px 0; padding:0}
ul.elist li{padding:10px 0; border-bottom:1px solid var(--line)}
/* S72. Essay figures. A committed image and its caption, nothing that loads or runs off-site. */
figure.essay-figure{margin:22px 0; padding:0}
figure.essay-figure img{display:block; max-width:100%; height:auto; border:1px solid var(--line);
  border-radius:8px; background:var(--panel)}
figure.essay-figure figcaption{margin-top:8px; font-size:13px; line-height:1.5; color:var(--muted)}

/* S67-1. Progressive disclosure. The method blocks are still on the page and still one click from
   the composites; they are simply no longer the first thing a stranger reads. */
details.method{border:1px solid var(--line); border-radius:8px; background:var(--panel);
  margin:18px 0; padding:0}
details.method>summary{cursor:pointer; padding:11px 14px; font-size:14.5px; font-weight:600;
  color:var(--ink); list-style:none}
details.method>summary::-webkit-details-marker{display:none}
details.method>summary:before{content:"\\25B8"; color:var(--faint); margin-right:8px; font-size:12px}
details.method[open]>summary:before{content:"\\25BE"}
details.method>summary:focus-visible{outline:2px solid var(--blue); outline-offset:-2px}
details.method .dbody{padding:0 14px 12px}
details.method .dbody>section:first-child h2:first-child,
details.method .dbody h2:first-child{margin-top:6px}

/* S67-1/S67-2. The front door and the two exemplar charts. Equal columns are an Article IV
   requirement, not a layout preference: one party rendered wider is a claim. */
.frontdoor{font-size:19px; line-height:1.5; margin:18px 0 4px; color:var(--ink)}
.frontdoor-links{font-size:14.5px; color:var(--muted); margin:0 0 6px}
.exemplars{display:grid; grid-template-columns:1fr 1fr; gap:18px; margin:14px 0 6px}
@media(max-width:720px){.exemplars{grid-template-columns:1fr}}
.exemplar h3{font-size:14px; margin:0 0 4px; font-weight:600}
.exemplar .xphrase{font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:14px;
  font-weight:700; word-break:break-word}
.exemplar .xempty{color:var(--faint); font-size:14px; margin:10px 0}
.selrule{font-size:12.5px; color:var(--faint); margin:4px 0 0}
.surface{font-size:15px; margin:2px 0 0; color:var(--ink)}
.surface .slabel{font-size:11.5px; text-transform:uppercase; letter-spacing:.08em; color:var(--faint);
  margin-right:6px}
.normkey{font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:12.5px; color:var(--faint)}

footer.site{border-top:1px solid var(--line); margin-top:50px; padding-top:16px; color:var(--faint); font-size:13px}
footer.site a{color:var(--muted)}
""".strip()


def page(title: str, body: str, depth: int = 0, description: str = "", path: str = "",
         card: str = "", card_alt: str = "") -> str:
    """Wrap page ``body`` in the shared shell. ``depth`` = subdir levels below
    the site root (0 for /index.html, 1 for /day/*.html and /phrases/*.html).
    ``path`` = this page's path relative to the site root (e.g. "day/2026-07-18.html"), used to build
    the absolute og:url / canonical. It matches the value the caller appends to ``written``.
    ``card`` = this page's own share card relative to the site root, or "" to use the brand card."""
    root = "../" * depth
    # Dark features (docs/11-BUILD-PROGRAM.md) link into the nav only once their FEATURES flag
    # flips True in a commit (the release act). Built-but-unreleased => no public link.
    dark_nav = ""
    if config.feature_on("archive"):
        dark_nav += f'<a href="{root}archive/index.html">Archive</a>'
    if config.feature_on("concordance"):
        dark_nav += f'<a href="{root}concordance.html">Concordance</a>'
    if config.feature_on("awards"):
        dark_nav += f'<a href="{root}awards.html">Awards</a>'
    if config.feature_on("event_alarm"):
        dark_nav += f'<a href="{root}{alarm_page.PATH}">Alarm</a>'
    if _MEMBERS_RENDERED and config.feature_on("member_pages"):
        dark_nav += f'<a href="{root}members/index.html">Members</a>'
    if config.feature_on("words_beside_votes") and (DERIVED / "votes" / "index.json").is_file():
        dark_nav += f'<a href="{root}votes/index.html">Votes</a>'
    if config.feature_on("phrase_search"):
        dark_nav += f'<a href="{root}phrases/search.html">Search</a>'
    # The signed post log links into the nav only once the accounts have actually posted (§Session-8);
    # pre-launch it exists at /posts.html but isn't advertised as an empty page.
    if HAS_POSTS:
        dark_nav += f'<a href="{root}posts.html">Posts</a>'
    # Same rule, one step stricter: essays are not merely unlinked while empty, they are unwritten
    # (S67-7a). Content presence is the gate; there is no flag to forget to flip.
    if HAS_ESSAYS:
        dark_nav += f'<a href="{root}essays/index.html">Essays</a>'
    nav = (
        f'<a href="{root}index.html">Today</a>'
        # The date archive is NAVIGATION to already-public pages, not a feature: the day pages have
        # always been written and permanent, but nothing linked to them (index.html pointed at zero
        # of them and the prev/next chain had no entry point). So it is ungated — a FEATURES flag
        # here would be gating the table of contents of a book that is already on the shelf.
        f'<a href="{root}day/index.html">Days</a>'
        f'<a href="{root}phrases/index.html">Phrases</a>'
        # docs/39 H1. The exports page has always been written and has never been linked from
        # anywhere, so the one artifact a researcher would actually reuse was reachable only by
        # guessing its URL. Ungated for the same reason the day archive is: this is navigation to a
        # page that is already public, not a feature release.
        f'<a href="{root}api/index.html">Data</a>'
        f'<a href="{root}corrections/index.html">Corrections</a>'
        f'<a href="{root}status/index.html">Status</a>'
        f'{dark_nav}'
        f'<a href="{root}methodology.html">Methodology</a>'
        f'<a href="{root}about.html">About</a>'
    )
    desc = esc(description) if description else esc(public_strings.DEFAULT_DESCRIPTION)
    # LINK CARDS (docs/23 §7.5 amendment 2). Every share of this site — the launch announce, the
    # receipts link in every composite thread, every reader's repost — is unfurled by a crawler that
    # sees only these tags. Without them the card is a bare imageless URL.
    #
    # THE RULE, and it is a privacy rule, not a style one: og values are built HERE, from this
    # function's own `title`/`description` arguments, and from nothing else. They must never be
    # assembled at a call site and never sourced from composite prose
    # (`day_json["daily_lines"][p]["composite"]`). Composites pass through `privacy_correct_line()`
    # at render time, which can return `withheld` or `recomposed` under Article XIII — meta tags are
    # a surface no audit scans and no reader sees, so sourcing them from raw prose would republish
    # exactly the text the page body deliberately withheld. Both values below are already escaped
    # (`esc(..., quote=True)`), which also closes attribute injection: real composites contain
    # literal double quotes.
    canonical = f"{config.SITE_URL}/" if path in ("", "index.html") else f"{config.SITE_URL}/{path}"
    # S67-3. A page unfurls with its OWN numbers when a card was built for it, and with the brand
    # card when one was not. The fallback is the whole safety story for the card builder: it runs
    # optional and skip-and-log, so "no card" has to be an ordinary, silent, correct outcome.
    og_image = f"{config.SITE_URL}/{card}" if card else f"{config.SITE_URL}/{config.OG_IMAGE}"
    og_alt = esc(card_alt) if (card and card_alt) else esc(public_strings.OG_IMAGE_ALT)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{desc}">
<title>{esc(title)}</title>
<link rel="canonical" href="{esc(canonical)}">
<link rel="alternate" type="application/atom+xml" title="OnScript daily feed" href="{esc(config.SITE_URL)}/feed.xml">
<link rel="alternate" type="application/atom+xml" title="OnScript corrections feed" href="{esc(config.SITE_URL)}/corrections/feed.xml">
<link rel="alternate" type="application/atom+xml" title="OnScript watchlist alerts" href="{esc(config.SITE_URL)}/alerts/feed.xml">
<link rel="icon" type="image/png" href="{root}favicon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="OnScript">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:image:width" content="{config.OG_IMAGE_W}">
<meta property="og:image:height" content="{config.OG_IMAGE_H}">
<meta property="og:image:alt" content="{og_alt}">
<meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style>
<script defer src="/_vercel/insights/script.js"></script>
</head>
<body>
<div class="wrap">
<a class="skip-link" href="#main-content">Skip to main content</a>
<header class="site">
  <div class="brand"><a href="{root}index.html">OnScript</a></div>
  <div class="tag">{esc(public_strings.TAGLINE)}</div>
</header>
<nav class="top" aria-label="Primary">{nav}</nav>
<main id="main-content">
<p class="promptmeta">{esc(public_strings.AUTOMATED_MEASUREMENT_LABEL)}</p>
{body}
</main>
<footer class="site">
  <p>{esc(public_strings.SYMMETRY_PROMISE)} See the <a href="{root}methodology.html">Methodology</a>.
  {esc(public_strings.CITATION_PROMISE)}</p>
  <p>Feeds: <a href="{root}feed.xml">daily readings</a> &middot;
  <a href="{root}corrections/feed.xml">corrections</a> &middot;
  <a href="{root}alerts/feed.xml">watchlist alerts</a>. Machine-readable exports are on the
  <a href="{root}api/index.html">Data</a> page.</p>
  <p>{esc(public_strings.ANALYTICS_DISCLOSURE)} No third-party requests and no advertising.</p>
</footer>
</div>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Per-page share cards (S67-3): read, never built, here
# ---------------------------------------------------------------------------
# The card builder (pipeline/cards.py) owns the pixels AND the alt text, and publishes both through
# one manifest it writes next to the images. The renderer never re-derives an alt string from a
# filename: that is a second authority for one fact, and the two drift the first time the card
# design changes (docs/37 rules 1 and 6). An absent or unreadable manifest means every page falls
# back to the brand card, which is the correct behavior when the optional builder was skipped.
_CARD_INDEX: dict = {}


def load_card_index() -> dict:
    """{key: {"path":..., "alt":...}} from the card manifest, or {} when no cards were built."""
    data = _load_json(OUT / config.OG_CARD_DIR / "index.json")
    cards = data.get("cards") if isinstance(data, dict) else None
    return cards if isinstance(cards, dict) else {}


def _card_for(key: str) -> dict:
    """page() keyword arguments for this page's own card, or {} to inherit the brand card."""
    entry = _CARD_INDEX.get(key)
    if not isinstance(entry, dict):
        return {}
    path, alt = entry.get("path"), entry.get("alt")
    if not path or not alt or not (OUT / path).exists():
        return {}
    return {"card": str(path), "card_alt": str(alt)}


# ---------------------------------------------------------------------------
# Inline SVG charts (no external libs)
# ---------------------------------------------------------------------------
# Party hues come from the stylesheet so one definition serves both themes. The literal hexes that
# used to live here rendered as smudges against the S67-5 dark panel, and a party cue that is
# legible for one side and not the other is an Article IV problem, not a styling one.
_SPARK_COLOR = {"D": "var(--blue)", "R": "var(--red)"}
# The non-color cue. Color alone cannot carry the party distinction: about one man in twelve cannot
# separate these two hues, and a chart screenshotted in grayscale loses them for everyone. D is the
# solid line, R the dashed one, on every chart the site draws.
_SERIES_DASH = {"D": "", "R": "6 4"}


def _series_legend(labels: tuple[str, ...] = ("D", "R")) -> str:
    """The text legend that names each party's line AND its dash pattern.

    The swatch is a CSS border, not an inline SVG: a decorative swatch has nothing to put in a
    <title>/<desc>, and the site's accessibility rule is that every SVG it emits carries both."""
    bits = []
    for party in labels:
        style = "dashed" if _SERIES_DASH.get(party) else "solid"
        bits.append(
            f'<span class="sw" style="border-top-style:{style}; '
            f'border-color:{_SPARK_COLOR.get(party, "var(--blue)")}"></span>'
            f'{esc(PARTY_NAME.get(party, party))} <span class="faint">({style} line)</span>'
        )
    return '<p class="legend">' + "&nbsp;&nbsp;&nbsp;".join(bits) + "</p>"


def sparkline_svg(values, width: int = 120, height: int = 28, party: str | None = None) -> str:
    """Tiny inline SVG sparkline for a list of numeric values (max(D,R) per day). Colored by the
    phrase's leading party so a red-dominant phrase's trend isn't drawn in Democratic blue (§S7 D)."""
    color = _SPARK_COLOR.get(party or "", "var(--blue)")
    vals = [max(0, int(v)) for v in values if v is not None]
    if len(vals) < 2:
        # Not enough points: draw a flat baseline so the cell isn't empty.
        return (
            f'<svg class="spark" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
            f'role="img"><title>Phrase trend</title><desc>No trend series is available.</desc>'
            f'<line x1="1" y1="{height-3}" x2="{width-1}" y2="{height-3}" stroke="var(--axis)" stroke-width="1"/></svg>'
        )
    vmax = max(vals) or 1
    n = len(vals)
    pad = 2
    innerw = width - 2 * pad
    innerh = height - 2 * pad
    pts = []
    for i, v in enumerate(vals):
        x = pad + (innerw * i / (n - 1))
        y = pad + innerh - (innerh * v / vmax)
        pts.append(f"{x:.1f},{y:.1f}")
    poly = " ".join(pts)
    lastx, lasty = pts[-1].split(",")
    return (
        f'<svg class="spark" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img"><title>Phrase trend</title><desc>{n} observations; peak {vmax} independent sources.</desc>'
        f'<polyline fill="none" stroke="{color}" stroke-width="1.5" '
        f'stroke-linejoin="round" stroke-linecap="round" points="{poly}"/>'
        f'<circle cx="{lastx}" cy="{lasty}" r="1.8" fill="{color}"/></svg>'
    )


def curve_svg(series, width: int = 900, height: int = 260, *, peak_label: bool = True) -> str:
    """The adoption curve: distinct offices carrying one phrase, per party, per day.

    ``series`` is the chronological list of {"day":..,"D":..,"R":..,"I":..}.

    THE CHART IS COUNTS AND DATES AND NOTHING ELSE. The rule that keeps composite prose and source
    statement text out of Atom entries and og: values applies inside an SVG for exactly the same
    reason: an <title>/<desc> is read by screen readers and scraped by crawlers, it is not
    scanned by any publication audit, and privacy_correct_line() never runs on it. Everything
    written below is derived from the numeric series and its day strings.

    Both series are drawn with a dash pattern as well as a hue (``_SERIES_DASH``), so the party
    distinction survives color blindness, grayscale printing and a screenshot run through a filter.

    NO CLOCK (docs/37 rule 5). Every coordinate is a pure function of ``series``, so two renders of
    the same input are byte-identical; tests/test_s67_charts.py holds that.
    """
    rows = [r for r in (series or []) if isinstance(r, dict) and r.get("day")]
    if len(rows) < 2:
        return '<p class="faint">Not enough data points to plot an adoption curve.</p>'

    left, right, top, bottom = 44, 14, 14, 34
    plot_w = width - left - right
    plot_h = height - top - bottom
    n = len(rows)

    d_vals = [max(0, int(r.get("D") or 0)) for r in rows]
    r_vals = [max(0, int(r.get("R") or 0)) for r in rows]
    vmax = max(d_vals + r_vals + [1])

    def x_of(i):
        return left + (plot_w * i / (n - 1))

    def y_of(v):
        return top + plot_h - (plot_h * v / vmax)

    def poly_for(vals):
        return " ".join(f"{x_of(i):.1f},{y_of(v):.1f}" for i, v in enumerate(vals))

    d_peak, r_peak = max(d_vals or [0]), max(r_vals or [0])
    parts = [
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" preserveAspectRatio="xMinYMin meet" style="min-width:{width}px">'
        '<title>Adoption curve: independent sources (single offices or joint releases) using this phrase each day, by party</title>'
        + (f'<desc>Democratic sources, drawn as a solid line, peak at {d_peak} on one day; '
           f'Republican sources, drawn as a dashed line, peak at {r_peak}. ' if peak_label else
           '<desc>Democratic sources are drawn as a solid line and Republican sources as a dashed line. '
           'At least one day is undercounted. ') +
        f'The horizontal axis runs from {esc(rows[0].get("day"))} through '
        f'{esc(rows[-1].get("day"))}; the vertical axis counts independent sources, '
        f'from 0 to {vmax}.</desc>'
    ]
    # y gridlines + labels (0, mid, max)
    for frac in (0.0, 0.5, 1.0):
        yv = vmax * frac
        yy = y_of(yv)
        parts.append(
            f'<line x1="{left}" y1="{yy:.1f}" x2="{width-right}" y2="{yy:.1f}" '
            f'stroke="var(--grid)" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{left-6}" y="{yy+4:.1f}" text-anchor="end" '
            f'font-size="11" fill="var(--axistext)">{int(round(yv))}</text>'
        )
    # axes
    parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="var(--axis)" stroke-width="1"/>')
    parts.append(
        f'<line x1="{left}" y1="{top+plot_h}" x2="{width-right}" y2="{top+plot_h}" stroke="var(--axis)" stroke-width="1"/>'
    )
    # R then D so D (usually the mover) sits on top. R is dashed, D solid: the non-color cue.
    parts.append(
        f'<polyline fill="none" stroke="{_SPARK_COLOR["R"]}" stroke-width="1.8" '
        f'stroke-dasharray="{_SERIES_DASH["R"]}" '
        f'stroke-linejoin="round" points="{poly_for(r_vals)}"/>'
    )
    parts.append(
        f'<polyline fill="none" stroke="{_SPARK_COLOR["D"]}" stroke-width="2" '
        f'stroke-linejoin="round" points="{poly_for(d_vals)}"/>'
    )
    # peak marker on the higher-of-the-two series
    combined = [max(a, b) for a, b in zip(d_vals, r_vals)]
    peak_i = combined.index(max(combined))
    peak_v = combined[peak_i]
    px, py = x_of(peak_i), y_of(peak_v)
    parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.2" fill="var(--ink)"/>')
    label = f"peak {peak_v} &middot; {esc(rows[peak_i].get('day'))}"
    anchor = "end" if px > width * 0.7 else "start"
    dx = -6 if anchor == "end" else 6
    if peak_label:              # off, here and in <desc>, when the caller holds a higher count
        parts.append(
            f'<text x="{px+dx:.1f}" y="{py-6:.1f}" text-anchor="{anchor}" '
            f'font-size="11" fill="var(--ink)">{label}</text>'
        )
    # sampled x-axis date labels (~5 across)
    n_labels = min(5, n)
    seen = set()
    for k in range(n_labels):
        i = round((n - 1) * k / (n_labels - 1)) if n_labels > 1 else 0
        if i in seen:
            continue
        seen.add(i)
        xx = x_of(i)
        anchor = "start" if k == 0 else ("end" if k == n_labels - 1 else "middle")
        parts.append(
            f'<text x="{xx:.1f}" y="{top+plot_h+16:.1f}" text-anchor="{anchor}" '
            f'font-size="11" fill="var(--axistext)">{esc(rows[i].get("day"))}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Homepage adoption exemplars (S67-2b)
# ---------------------------------------------------------------------------
# The trailing window the two exemplar picks are drawn from. It is a DISPLAY window, not a
# measurement threshold: nothing downstream reads it, moving it changes which phrase is illustrated
# and no published number.
ADOPTION_WINDOW_DAYS = 90


def _window_rows(pdata: dict, anchor_day: str, window_days: int) -> list[dict]:
    """The public-window series rows falling inside the trailing window that ends at ``anchor_day``.

    ``anchor_day`` is supplied by the caller (the day the homepage is showing), never read from a
    clock: a chart whose contents depend on when the renderer ran cannot be reproduced, and RUN C
    re-renders published days months later (docs/37 rule 5)."""
    try:
        end = datetime.strptime(anchor_day, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return []
    start = (end - timedelta(days=window_days - 1)).isoformat()
    end_s = end.isoformat()
    return [r for r in public_phrase_window(pdata)["series"]
            if isinstance(r.get("day"), str) and start <= r["day"] <= end_s]


_SHARED_LINKS: dict = {}


def own_text_evidence(record):
    """An evidence record without the receipts whose stored text is a website box or another item
    (office_gaps.shared_text_links), its counts lowered to match. phrase_evidence applies the same rule when it
    builds the record; this keeps a record built before the rule off the page."""
    path = DERIVED / "office-gaps.json"
    stamp = (str(path), path.stat().st_mtime_ns if path.is_file() else 0)
    if stamp not in _SHARED_LINKS:
        _SHARED_LINKS.clear()
        _SHARED_LINKS[stamp] = frozenset((_load_json(path) or {}).get("shared_text_links") or [])
    links = _SHARED_LINKS[stamp]
    if not links or not isinstance(record, dict):
        return record
    receipts = [r for r in record.get("receipts") or [] if isinstance(r, dict)]
    dropped = [r for r in receipts if r.get("url") and office_gaps.link_key(r["url"]) in links]
    if not dropped:
        return record
    counts = dict(record.get("counts") or {})
    for receipt in dropped:
        counts[receipt.get("party")] = max(0, int(counts.get(receipt.get("party")) or 0) - 1)
    return {**record, "receipts": [r for r in receipts if r not in dropped], "counts": counts,
            "grounded_units": max(0, int(record.get("grounded_units") or 0) - len(dropped))}


def evidence_over_peak(slug: str, peak, evidence: dict | None = None, *,
                       parties=config.COMPOSITE_PARTIES, since: str = "") -> dict | None:
    """{"party", "count", "day"} when the phrase's own source receipts ground more units for one party
    on one day than ``peak``, the highest count its daily record holds. None when they agree.

    The two are built separately. Where they disagree the receipts are the checked half (each unit was
    found in the source text), so the record undercounts and a page may not print its peak as one."""
    source = PHRASE_EVIDENCE if evidence is None else evidence
    record = own_text_evidence(((source or {}).get("phrases") or {}).get(slug))
    if not isinstance(record, dict) or str(record.get("peak_day") or "") < since:
        return None
    counts = record.get("counts") or {}
    count, party = max((int(counts.get(p) or 0), p) for p in parties)
    if count <= (peak or 0):
        return None
    return {"party": party, "count": count, "day": record.get("peak_day") or ""}


def adoption_exemplars(records, anchor_day: str, *, window_days: int = ADOPTION_WINDOW_DAYS,
                       floor: int | None = None) -> dict:
    """Pick one illustrative phrase PER PARTY, by rule, from ``records`` = [(slug, pdata)].

    THE RULE, and it is printed on the page under the charts so a reader can check the pick rather
    than trust it: for each party independently, the phrase with the highest single-day count of
    distinct offices FROM THAT PARTY inside the trailing window, among phrases that reached the
    coordination floor on some day in that window. Ties break to the earlier first appearance, then
    to the lexicographically first slug, so the pick is a pure function of the corpus and two runs
    over one corpus cannot disagree.

    INDEPENDENT PER PARTY (Article IV). The obvious implementation ranks every phrase once and takes
    the top two, and that implementation publishes the larger caucus twice on most days: the pooled
    top-20 measured 88 percent Democratic (#146). Each party is ranked against its own phrases and
    neither pick constrains the other, so a Republican recess week yields an honestly empty panel
    rather than a lowered bar.

    The floor is READ FROM ITS OWNER (config.CONCORDANCE_PEAK_FLOOR, the same coordination floor the
    on-script index and origination use) and never restated here: a second copy of a threshold is a
    threshold that drifts (docs/37 rule 1)."""
    floor = config.CONCORDANCE_PEAK_FLOOR if floor is None else floor
    best: dict[str, dict] = {}
    for slug, pdata in records:
        if not isinstance(pdata, dict):
            continue
        ngram = pdata.get("ngram") or ""
        # Art. XIII at the selection gate as well as the render gate: a suppressed phrase must not
        # even be a candidate for the most prominent chart on the site.
        if not ngram or privacy.is_suppressed(ngram):
            continue
        rows = _window_rows(pdata, anchor_day, window_days)
        if len(rows) < 2:
            continue
        first_seen = str((pdata.get("first_seen") or {}).get("date") or "")
        for party in config.COMPOSITE_PARTIES:
            peak, peak_day = 0, ""
            for row in rows:
                try:
                    value = max(0, int(row.get(party) or 0))
                except (TypeError, ValueError):
                    value = 0
                if value > peak:
                    peak, peak_day = value, row.get("day") or ""
            if peak < floor:
                continue
            # Sort key, most-preferred first: larger peak, earlier first appearance, then slug. A
            # record with no first-appearance date sorts LAST among equals rather than winning by
            # virtue of an empty string.
            key = (-peak, first_seen or "9999-99-99", str(slug))
            if party not in best or key < best[party]["_key"]:
                best[party] = {"_key": key, "slug": str(slug), "ngram": ngram, "peak": peak,
                               "peak_day": peak_day, "first_seen": first_seen, "series": rows}
    return {party: best.get(party) for party in config.COMPOSITE_PARTIES}


def adoption_exemplar_panel(exemplars: dict, depth: int = 0, *,
                            window_days: int = ADOPTION_WINDOW_DAYS,
                            floor: int | None = None,
                            slugs_with_pages: set | None = None) -> str:
    """Two equal-weight panels, one per party, plus the selection rule in small type."""
    floor = config.CONCORDANCE_PEAK_FLOOR if floor is None else floor
    root = "../" * depth
    slugs_with_pages = SLUGS_WITH_PAGES if slugs_with_pages is None else slugs_with_pages
    if not any(exemplars.get(party) for party in config.COMPOSITE_PARTIES):
        return ""
    columns = []
    for party in config.COMPOSITE_PARTIES:
        pick = exemplars.get(party)
        head = (f'<h3><span class="pill {esc(party)}">{esc(party)}</span> '
                f'{esc(PARTY_NAME.get(party, party))}</h3>')
        if not pick:
            columns.append(f'<div class="exemplar chartbox" data-party="{esc(party)}">{head}'
                           f'<p class="xempty">{esc(public_strings.ADOPTION_EMPTY_PANEL)}</p></div>')
            continue
        label = esc(pick["ngram"])
        if pick["slug"] in slugs_with_pages:
            label = f'<a href="{root}phrases/{esc(pick["slug"])}.html">{label}</a>'
        over = evidence_over_peak(pick["slug"], pick["peak"], parties=(party,),
                                  since=str(pick["series"][0].get("day") or ""))
        peak_text = (f'At least {esc(over["count"])} source units on {esc(over["day"])}.' if over
                     else f'Peak {esc(pick["peak"])} independent sources on {esc(pick["peak_day"])}.')
        curve = curve_svg(pick["series"], width=440, height=190, peak_label=not over)
        columns.append(
            f'<div class="exemplar chartbox" data-party="{esc(party)}">{head}'
            f'<p class="xphrase">{label}</p>'
            f'<p class="muted"><small>{peak_text}</small></p>'
            f'<div class="scroll">{curve}</div>'
            f'{_series_legend()}</div>'
        )
    rule = public_strings.ADOPTION_SELECTION_RULE.format(window=window_days, floor=floor)
    return (
        '<section class="adoption-exemplars"><h2>Where language spread this window</h2>'
        f'<div class="exemplars">{"".join(columns)}</div>'
        f'<p class="selrule">{esc(rule)}</p></section>'
    )


# ---------------------------------------------------------------------------
# Data discovery
# ---------------------------------------------------------------------------
def all_day_files():
    """Return sorted list of (day_str, dict) for every days/*.json file."""
    ddir = DERIVED / "days"
    out = []
    if not ddir.exists():
        return out
    for p in sorted(ddir.glob("*.json")):
        data = _load_json(p)
        if isinstance(data, dict) and data.get("day"):
            out.append((data["day"], data))
    out.sort(key=lambda t: t[0])
    return out


def phrase_page_slugs():
    """Set of slugs that have a phrases/<slug>.json page (so we only link real pages)."""
    pdir = DERIVED / "phrases"
    slugs = set()
    if pdir.exists():
        for p in pdir.glob("*.json"):
            if p.stem != "top":
                slugs.add(p.stem)
    return slugs


def phrase_records() -> list[tuple[str, dict]]:
    """Every phrase record as (slug, data), read once and sorted, so a render that needs the set
    twice (the exemplar picks and the phrase pages) cannot see two different corpora."""
    pdir = DERIVED / "phrases"
    out = []
    if pdir.exists():
        for p in sorted(pdir.glob("*.json")):
            if p.stem == "top":
                continue
            data = _load_json(p)
            if isinstance(data, dict) and data.get("ngram"):
                out.append((p.stem, data))
    return out


def has_daily_lines(day_data) -> bool:
    dl = day_data.get("daily_lines")
    return isinstance(dl, dict) and any(isinstance(dl.get(p), dict) for p in ("D", "R"))


def _atom_timestamp(day_data: dict) -> str:
    """A stable Atom timestamp sourced only from the day artifact's code-computed date."""
    day = str((day_data or {}).get("day") or "")
    try:
        datetime.strptime(day, "%Y-%m-%d")
    except ValueError:
        return "1970-01-01T00:00:00Z"
    return f"{day}T00:00:00Z"


def atom_feed(rendered: list[tuple[str, dict]], limit: int = 30) -> str:
    """Deterministic Atom feed: dates and aggregate phrase counts only, never authored prose."""
    entries = []
    selected = list(reversed(rendered[-limit:]))
    for day, data in selected:
        counts = {p: len(party_rows(data, p)) for p in config.COMPOSITE_PARTIES}
        url = f"{config.SITE_URL}/day/{day}.html"
        # The rows each party's column lists on the day page, at most ten. It counted the pooled top 20,
        # which files a phrase under one party only: 17 and 3 for a page that lists 10 and 10 (2026-12-23).
        summary = (f"Synchronized phrases listed on the day page, at most 10 per party: "
                   f"Democrats {counts['D']}, Republicans {counts['R']}.")
        entries.append(
            "<entry>"
            f"<title>OnScript — {esc(day)}</title><id>{esc(url)}</id>"
            f'<link href="{esc(url)}"/><updated>{_atom_timestamp(data)}</updated>'
            f"<summary>{esc(summary)}</summary></entry>"
        )
    updated = _atom_timestamp(selected[0][1]) if selected else "1970-01-01T00:00:00Z"
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<feed xmlns="http://www.w3.org/2005/Atom">'
        '<title>OnScript daily readings</title>'
        f'<author><name>{esc(SITE_AUTHOR)}</name></author>'
        f"<id>{esc(config.SITE_URL)}/feed.xml</id>"
        f'<link href="{esc(config.SITE_URL)}/feed.xml" rel="self"/>'
        f'<link href="{esc(config.SITE_URL)}/"/>'
        f"<updated>{updated}</updated>{''.join(entries)}</feed>\n"
    )


def corrections_feed(rows: list[dict]) -> str:
    """Deterministic Atom feed for the structured correction ledger."""
    entries = []
    ordered = sorted(rows, key=lambda row: (row.get("logged", ""), row.get("correction_id", "")),
                     reverse=True)
    for row in ordered:
        cid = row["correction_id"]
        url = f"{config.SITE_URL}/corrections/{cid}.html"
        updated = f'{row["logged"]}T00:00:00Z'
        entries.append(
            "<entry>"
            f"<title>Correction: {esc(row.get('day'))}</title><id>{esc(url)}</id>"
            f'<link href="{esc(url)}"/><updated>{updated}</updated>'
            f"<summary>{esc(row.get('description'))}</summary></entry>"
        )
    updated = (f'{ordered[0]["logged"]}T00:00:00Z' if ordered
               else "1970-01-01T00:00:00Z")
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<feed xmlns="http://www.w3.org/2005/Atom">'
        '<title>OnScript corrections</title>'
        f'<author><name>{esc(SITE_AUTHOR)}</name></author>'
        f'<id>{esc(config.SITE_URL)}/corrections/feed.xml</id>'
        f'<link href="{esc(config.SITE_URL)}/corrections/feed.xml" rel="self"/>'
        f'<link href="{esc(config.SITE_URL)}/corrections/index.html"/>'
        f'<updated>{updated}</updated>{"".join(entries)}</feed>\n'
    )


def correction_permalink_body(row: dict, available_days: set[str] | None = None) -> str:
    available = available_days or set()
    affected = " ".join(
        (f'<a href="../day/{esc(day)}.html">{esc(day)}</a>' if day in available else esc(day))
        for day in row.get("affected_days", [])
    ) or "No day page"
    lifecycle = corrections.lifecycle(row)
    original = (f'<a href="{esc(lifecycle["original_url"])}">Original rendering</a>'
                if lifecycle.get("original_url") else "Original rendering unavailable")
    corrected = (f'<a href="{esc(lifecycle["corrected_url"])}">Corrected rendering</a>'
                 if lifecycle.get("corrected_url") else "Corrected rendering unavailable")
    return (
        f'<h1>Correction</h1><p class="subhead mono">{esc(row.get("correction_id"))}</p>'
        f'<p><strong>Logged:</strong> {esc(row.get("logged"))}<br>'
        f'<strong>Severity:</strong> {esc(row.get("severity"))}<br>'
        f'<strong>Status:</strong> {esc(row.get("status"))}</p>'
        f'<p><strong>Affected record:</strong> {esc(row.get("day"))}</p>'
        f'<p><strong>Affected day pages:</strong> {affected}</p>'
        f'<p><strong>Timeline:</strong> detected {esc(lifecycle.get("detected_at"))}; '
        f'acknowledged {esc(lifecycle.get("acknowledged_at"))}; corrected '
        f'{esc(lifecycle.get("corrected_at") or "open")}.</p>'
        f'<p>{original} &middot; {corrected}</p>'
        f'<h2>What happened</h2><p>{esc(row.get("description"))}</p>'
        f'<h2>Resolution</h2><p>{esc(row.get("resolution"))}</p>'
        '<p><a href="index.html">All corrections</a></p>'
    )


def corrections_index_body(rows: list[dict]) -> str:
    items = []
    for row in sorted(rows, key=lambda item: (item.get("logged", ""), item.get("correction_id", "")),
                      reverse=True):
        items.append(
            f'<li><a href="{esc(row["correction_id"])}.html">{esc(row.get("logged"))}: '
            f'{esc(row.get("day"))}</a> <span class="pill">{esc(row.get("severity"))}</span></li>'
        )
    listing = "".join(items) or '<li class="muted">No corrections have been logged.</li>'
    template = (
        "Page URL:\nExact sentence or figure:\nWhat appears wrong:\n"
        "Supporting source:\nPreferred contact for follow-up (optional):"
    )
    return (
        '<h1>Corrections</h1><p class="subhead">Corrections are dated records. They are never '
        'silent edits.</p>'
        f'<p>Corrections to date: <strong>{len(rows)}</strong>. '
        '<a href="feed.xml">Subscribe to the corrections feed.</a></p>'
        f'<ol>{listing}</ol>'
        '<h2>Report a possible error</h2>'
        + (f'<p>Write to <a href="mailto:{esc(config.CONTACT_EMAIL)}">{esc(config.CONTACT_EMAIL)}</a> or '
           'open an issue in the public source repository. ' if config.CONTACT_EMAIL else
           '<p>Open an issue in the public source repository. ')
        + 'Do not include private personal information. Copy this template:</p>'
        f'<pre>{esc(template)}</pre>'
        f'<p><a href="{esc(config.REPO_URL)}/issues/new">Open a correction report</a>.</p>'
    )


def day_corrections(day: str, depth: int) -> str:
    rows = corrections.for_day(day, CORRECTIONS)
    if not rows:
        return ""
    root = "../" * depth
    links = ", ".join(
        f'<a href="{root}corrections/{esc(row["correction_id"])}.html">'
        f'{esc(row["correction_id"])}</a>' for row in rows
    )
    return (
        f'<div class="banner"><strong>Correction record:</strong> This day is covered by '
        f'{links}.</div>'
    )


def sitemap(page_paths: list[str]) -> str:
    """Every and only the HTML paths emitted by this build, in deterministic order."""
    urls = []
    for path in sorted(set(page_paths)):
        if path == "404.html":
            continue
        url = f"{config.SITE_URL}/" if path == "index.html" else f"{config.SITE_URL}/{path}"
        urls.append(f"<url><loc>{esc(url)}</loc></url>")
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{''.join(urls)}</urlset>\n"
    )


# ---------------------------------------------------------------------------
# Honesty banner
# ---------------------------------------------------------------------------
# Genuine LLM-voice generators — the ONLY values that mean the composite came from the language
# model. Any other generator (dry_run, deterministic, or a legacy 'sonnet_batch' label) is a
# template stub: the honesty banner discloses it as "not a language model". The real Sonnet voice
# is not yet wired (§Session-5 HIGH-2) — until it is, no day carries one of these, so every day is
# honestly flagged as a stub. When the live voice IS wired, its generator label is added here in the
# SAME commit that wires it.
PRODUCTION_GENERATORS = {"llm", "production", "sonnet_direct"}
_STUB_VOICE_MSG = {
    "dry_run": "dry-run stub",
    "deterministic": "deterministic template (not the language model)",
}


def privacy_correct_line(party: str, day_data) -> tuple[dict | None, list, str]:
    """RENDER-TIME Article XIII correction for one party-day. Returns (line, talking_points, state)
    where state is "clean" | "recomposed" | "readmitted" | "reclassified" | "withheld". The cause of a
    withholding is `corrected_line`'s fourth element (S74-15 P4b)."""
    return corrected_line(party, day_data)[:3]


def corrected_line(party: str, day_data) -> tuple[dict | None, list, str, dict | None]:
    """privacy_correct_line plus the recorded cause of a "withheld" state: {"cause": "privacy" |
    "admission" | "eligibility" | "verifier", "categories": [...]} or None when not withheld.

    S74-15 P4b: "withheld" was rendered as "withheld under the privacy floor" whatever withheld it.
    On 2026-09-16 R the re-composed deterministic text failed quote binding; no private name was
    involved, so that page stated a false reason.

    Why render-time and not a one-time JSON rewrite: a rewrite is undone by the next cloud run that
    rebuilds the day, and protects no future day. Render-time is idempotent and re-applies forever —
    the same argument _voice_flags already makes for correcting historical pages without re-assembly.
    It is also the ONLY option here: local state ends 2026-07-09, so the affected days cannot be
    rebuilt locally, and a cloud re-assemble would call the paid voice.

    The re-composition is honest rather than cosmetic because distill._compose_dry(stats) takes STATS
    AND NOTHING ELSE — no ledger, no network, $0 — so "generator: deterministic" is LITERALLY TRUE:
    it is the same function the pipeline itself uses, and this system's established trusted
    degradation path (distill.py already falls Sonnet -> deterministic on verify failure).

    The rejected alternative — regex-excising the offending clause — would yield text Sonnet never
    wrote, still badged sonnet_direct/claude-sonnet-5: fabrication-by-editing."""
    dl = day_data.get("daily_lines") or {}
    line = dl.get(party) if isinstance(dl, dict) else None
    tps_all = (day_data.get("talking_points") or {}).get(party, []) \
        if isinstance(day_data.get("talking_points"), dict) else []
    tps, tps_dropped = privacy.filter_talking_points(tps_all)
    class_count = len(tps)
    tps = [
        row for row in tps
        if eligibility.classify_claim(row, day=day_data.get("day"))["surface_class"] != "unknown"
    ]
    class_dropped = len(tps) < class_count
    # docs/19 §4b — the render-time ADMISSION floor rides HERE (alongside privacy) so the composite is
    # re-derived from the SAME surviving set: drop connective/attribution scaffold talking points, so an
    # already-published day's PROSE never narrates a phrase whose receipt was removed (the 07-17 D line
    # narrated three scaffold keys that the receipts now drop). New days are gated at generation
    # (run_assemble); this is the retroactive half, on the same trusted deterministic degradation path.
    _n_tp = len(tps)
    tps = [t for t in tps if not boilerplate.is_scaffold_key((t or {}).get("label", ""))]
    adm_dropped = len(tps) < _n_tp
    if not isinstance(line, dict):
        return line, tps, "clean", None

    composite = (line.get("structured_output") or {}).get("composite") or line.get("composite") or ""
    stats_raw = line.get("stats")
    stats, stats_dropped = privacy.filter_stats(stats_raw)
    if isinstance(stats, dict):
        _s_all = stats.get("talking_points") or []
        _s_kept = [t for t in _s_all if not boilerplate.is_scaffold_key((t or {}).get("label", ""))]
        if len(_s_kept) < len(_s_all):
            stats = {**stats, "talking_points": _s_kept}
            adm_dropped = True
        stats = dict(stats)
        for key in ("talking_points", "selected_claims"):
            if key not in stats:
                continue
            source = [row for row in (stats.get(key) or []) if isinstance(row, dict)]
            kept = [
                row for row in source
                if eligibility.classify_claim(row, day=day_data.get("day"))["surface_class"] != "unknown"
            ]
            if len(kept) < len(source):
                class_dropped = True
                stats[key] = kept
        top = stats.get("top_phrase")
        if isinstance(top, dict) and top.get("text"):
            classified_top = eligibility.classify_phrase(
                top["text"], day=day_data.get("day"), family_count=top.get("family_count"),
            )
            if classified_top["surface_class"] == "unknown":
                stats["top_phrase"] = None
                class_dropped = True
        if class_dropped:
            stats["eligibility_withheld_count"] = max(
                1, int(stats.get("eligibility_withheld_count") or 0)
            )
    priv_dropped = tps_dropped or stats_dropped or privacy.is_suppressed(composite)
    if not (priv_dropped or adm_dropped or class_dropped):
        return line, tps, "clean", None
    cause = {"cause": "privacy" if priv_dropped else "admission" if adm_dropped else "eligibility",
             "categories": []}

    # Something in this line must not publish — it names a private individual (privacy) and/or a
    # talking point was bound by connective/attribution scaffolding (docs/19 §4b). Either way, re-derive
    # the composite from the FILTERED stats so the prose matches the surviving receipts.
    if not isinstance(stats, dict):
        return None, tps, "withheld", cause    # no stats to recompose from -> withhold, never guess
    selected_stats = (stats.get("selected_claims") if "selected_claims" in stats
                      else stats.get("talking_points") or [])
    has_quote = any((t or {}).get("quote") for t in selected_stats)
    top = stats.get("top_phrase")
    if (not has_quote and not (isinstance(top, dict) and top.get("text"))
            and (priv_dropped or adm_dropped)):
        # Everything measurable was suppressed. Withholding is RIGHT here: _compose_dry would emit
        # "No phrase was shared by 3 or more of us today" — a fabricated silence FINDING manufactured
        # by our own privacy fix (Art. II). allow_absence_claim=False stops that line; withholding
        # stops the empty shell it would leave.
        return None, tps, "withheld", cause

    text = distill._quiet_dry(stats) if line.get("quiet") \
        else distill._compose_dry(
            stats, allow_absence_claim=class_dropped and not (priv_dropped or adm_dropped)
        )

    # The STORED verifier block describes the SONNET text; rendering "verifier: passed" over a
    # swapped composite would attest text that is no longer published. Re-verify what we publish.
    ok, _reasons = verify.verify_daily_line(
        {"composite": text}, json.dumps(stats, ensure_ascii=False), stats=stats
    )
    if not ok:
        return None, tps, "withheld", {"cause": "verifier",
                                       "categories": verify.daily_line_reason_categories(_reasons)}
    out = dict(line)
    out["composite"] = text
    sentence_claims = contracts.sentence_claims(text, stats)
    structured_output = {"composite": text, "sentence_claims": sentence_claims}
    out["structured_output"] = structured_output
    out["composite_state"] = "corrected"
    out["measurement_lead"] = out.get("measurement_lead") or distill.measurement_lead(
        party, day_data.get("day"), stats.get("statements")
    )
    generation = dict(out.get("generation_hashes") or {})
    generation["method"] = distill.STRUCTURED_COMPOSITE_VERSION
    generation["response_sha256"] = distill._record_hash(structured_output)
    out["generation_hashes"] = generation
    out["generator"] = "deterministic"      # literally true: distill's own composer produced this
    out.pop("model", None)                  # a stale 'claude-sonnet-5' would falsely claim authorship
    out["verifier"] = {"checked": True, "passed": True, "reasons": []}
    out["_privacy_corrected"] = priv_dropped
    out["_admission_corrected"] = adm_dropped
    out["_eligibility_corrected"] = class_dropped
    # A privacy drop is the stronger disclosure and owns the banner; an ADMISSION-only correction is a
    # distinct reason ("readmitted") so the banner never claims a private name was removed when it was a
    # scaffold key. Both relabel generator="deterministic", so the honest "deterministic template" note
    # fires either way.
    return out, tps, (
        "recomposed" if priv_dropped else "readmitted" if adm_dropped else "reclassified"
    ), None


def privacy_states(day_data) -> dict:
    """Return each party's clean, recomposed, withheld, readmitted, or reclassified state.

    The value is shared by the banner and panels. A corrected composite cannot render under an
    uncorrected banner. "recomposed" and "withheld" are Article XIII privacy states. "readmitted"
    is a scaffold-key correction. "reclassified" applies the current fail-closed classifier."""
    return {p: privacy_correct_line(p, day_data)[2] for p in ("D", "R")}


# S74-15 P4b. Plain-language names for verify.DAILY_LINE_REASON_CATEGORIES, plus "voice-error".
REJECTION_CATEGORY_TEXT = {
    "banned-style": "a banned style word",
    "uncounted-number": "a number the code did not compute",
    "member-count": "a count of members the code did not compute",
    "first-use": "a first office that the code did not supply",
    "unbound-quote": "a quote not bound to its claim's receipt",
    "claim-ids": "inconsistent claim identifiers",
    "sentence-mapping": "a quoted sentence that did not map to exactly one claim",
    "counted-phrase": "a quoted phrase other than the counted phrase",
    "ungrounded-quote": "a quote that was not verbatim member text",
    "voice-error": "no usable text from the model",
    "other": "another publication check",
}


def _category_clause(categories) -> str:
    labels = [REJECTION_CATEGORY_TEXT.get(c, REJECTION_CATEGORY_TEXT["other"]) for c in categories or []]
    return f" ({'; '.join(labels)})" if labels else ""


def composite_reasons(party: str, day_data) -> list[str]:
    """THE one source of every public explanation of a fallback or a withheld Daily Line (S74-15
    P4b, Constitution Article XVII). Plain-text clauses, rendered from the RECORDED state: the stored
    composite_state with its recorded rejection categories, then the render-time correction and its
    cause. Where a past day recorded no category, the clause says only that the model text failed a
    publication check, never a more specific cause it cannot show. Empty for a clean model line."""
    dl = day_data.get("daily_lines") or {}
    stored = dl.get(party) if isinstance(dl, dict) else None
    _line, _tps, pstate, cause = corrected_line(party, day_data)
    name = PARTY_NAME.get(party, party)
    out: list[str] = []
    stored_det: list[str] = []
    if isinstance(stored, dict):
        state = distill.state_for_line(stored)
        rejection = stored.get("rejection") if isinstance(stored.get("rejection"), dict) else {}
        model_cats = rejection.get("model_text") or []
        called = ((stored.get("usage") or {}).get("tokens_in") or 0) > 0
        if state == "deterministic_fallback":
            if model_cats == ["voice-error"]:
                out.append(f"{name}' line was composed deterministically because the model voice "
                           f"returned no usable text")
            elif model_cats:
                out.append(f"{name}' line was composed deterministically because the model-written "
                           f"text failed a publication check{_category_clause(model_cats)}")
            elif called:
                out.append(f"{name}' line was composed deterministically after the model text failed "
                           f"a publication check")
            else:
                out.append(f"{name}' line was composed deterministically; the model voice was not called")
        elif state == "withheld_no_eligible_claim":
            out.append(f"{name}' line is a deterministic count: no claim or shared phrase met the "
                       f"publication standard, so the model voice was not called")
        elif state == "withheld_verifier_failure":
            stored_det = (rejection.get("deterministic")
                          or verify.daily_line_reason_categories((stored.get("verifier") or {}).get("reasons")))
            first = ("the model text failed a publication check and then " if called else "")
            # S74-17 C: once a render-time correction re-composes the line, it was withheld when
            # published, and the page says so in the past tense rather than "is withheld".
            verb = ("was withheld when published" if pstate in ("recomposed", "readmitted", "reclassified")
                    else "is withheld")
            out.append(f"{name}' line {verb} because {first}the deterministic composite failed "
                       f"one too{_category_clause(stored_det)}")
    if pstate == "recomposed":
        out.append(f"{name}' Daily Line was re-composed by the deterministic composer because the "
                   f"stored version named a private individual")
    elif pstate == "readmitted":
        out.append(f"{name}' Daily Line was re-composed by the deterministic composer because a talking "
                   f"point was bound by connective or attribution phrasing rather than a shared message")
    elif pstate == "reclassified":
        out.append(f"{name}' Daily Line was re-composed by the deterministic composer because its "
                   f"measured phrases did not meet the current message-eligibility standard")
    elif pstate == "withheld":
        why = (cause or {}).get("cause")
        if why == "privacy":
            out.append(f"{name}' Daily Line is withheld under the privacy floor")
        elif why == "admission":
            out.append(f"{name}' Daily Line is withheld because its talking points were bound by "
                       f"connective or attribution phrasing")
        elif why == "eligibility":
            out.append(f"{name}' Daily Line is withheld because its measured phrases did not meet the "
                       f"current message-eligibility standard")
        elif (cause or {}).get("categories") != stored_det or not stored_det:
            out.append(f"{name}' Daily Line is withheld because its deterministic re-composition failed "
                       f"a publication check{_category_clause((cause or {}).get('categories'))}")
    return out


def honesty_state(day_data, symmetry):
    """Return (needs_banner, message, has_stub_voice). has_stub_voice is True when EITHER party's
    Daily Line was composed by a non-LLM template (dry_run / deterministic / any legacy non-production
    generator) — so the banner discloses "not a language model". It is False for a genuine LLM day
    that merely carries a transparency flag (quiet / fallback / degraded)."""
    flags = []
    has_stub_voice = False
    dl = day_data.get("daily_lines")
    if isinstance(dl, dict):
        for p in ("D", "R"):
            party = dl.get(p)
            if not isinstance(party, dict):
                continue
            gen = party.get("generator")
            if gen and gen not in PRODUCTION_GENERATORS:
                has_stub_voice = True
                label = _STUB_VOICE_MSG.get(gen, f"template stub (generator={esc(gen)})")
                flags.append(f"{PARTY_NAME[p]}' Daily Line is a <strong>{label}</strong>")
            if party.get("quiet"):
                flags.append(f"{PARTY_NAME[p]}' line is a <strong>quiet-day</strong> line (low volume)")
            if party.get("fallback"):
                flags.append(f"{PARTY_NAME[p]}' line used a <strong>fallback</strong>")
            ver = party.get("verifier") or {}
            if ver.get("checked") and ver.get("passed") is False:
                flags.append(f"{PARTY_NAME[p]}' line <strong>failed the citation verifier</strong>")
    if isinstance(symmetry, dict) and symmetry.get("degraded"):
        flags.append("today's run is <strong>degraded</strong> (see the symmetry audit)")
    if not flags:
        return False, "", has_stub_voice
    seen = []
    for f in flags:
        if f not in seen:
            seen.append(f)
    return True, "; ".join(seen), has_stub_voice


def banner_html(day_data, symmetry, depth: int = 1) -> str:
    need, msg, has_stub_voice = honesty_state(day_data, symmetry)
    # Art. XIII: a suppression-corrected day gets its OWN branch and its own reason. The
    # has_stub_voice tail below says the phrasing is "a placeholder until the live model voice is
    # wired in" — that copy is stale (the voice went live in Session 6b) and on a corrected day it
    # would state a FALSE REASON (voice not built) for what is actually privacy protection.
    pstates = privacy_states(day_data)
    # S74-15 P4b: every reason on this banner comes from composite_reasons, the one function that
    # reads the recorded state and category; no branch here states a cause of its own.
    reasons = [esc(r) for p in ("D", "R") for r in composite_reasons(p, day_data)]
    if any(s != "clean" for s in pstates.values()):
        # depth-correct: this banner also renders on index.html (depth 0), where "../" would 404.
        tail = (" Every number is the day&rsquo;s real measurement; nothing about the instrument or its "
                "thresholds changed, and the same rule is applied identically to both parties. "
                f'See the <a href="{"../" * depth}methodology.html">privacy floor</a> and the '
                "corrections log.")
        extra = f"{msg}; " if need else ""
        return f'<div class="banner">Honesty note: {extra}{"; ".join(reasons)}.{tail}</div>'
    if not need:
        return ""
    if has_stub_voice:
        # docs/39 M3, Article XVII. The old tail said the phrasing was "a placeholder until the
        # live model voice is wired in" while the other party's line on the same page carried
        # generator sonnet_direct and generated_verified. The model voice went live 2026-07-14;
        # a deterministic line is now a per-day outcome, not an unbuilt feature. The wording is
        # read live from public_strings so a review has one surface.
        # Authored copy, emitted like the sibling paragraphs on this page and not escaped, so the
        # reviewed wording survives verbatim in the page source. A test holds it to plain text.
        why = f"; {'; '.join(reasons)}" if reasons else ""
        return (f'<div class="banner">{public_strings.HOMEPAGE_HONESTY_NOTE} '
                f'On this day: {msg}{why}.</div>')
    # Genuine LLM voice, just a transparency flag (quiet / fallback / degraded).
    tail = " Numbers, quotes, and receipts are real and verified; the note above is a transparency flag."
    return f'<div class="banner">Honesty note: {msg}.{tail}</div>'


def _voice_flags(line: dict) -> list[str]:
    """Honest per-line voice provenance for the metaflags line, at RENDER time (so it corrects EVERY
    day page — including historical ones written before Session 5 — without re-assembly). A
    non-production generator (dry_run, deterministic, or the legacy 'sonnet_batch' mislabel) is
    deterministic TEMPLATE output; render it uniformly as such and SUPPRESS the stored model id — a
    stale 'claude-sonnet-5' would falsely claim language-model authorship and contradict the honesty
    banner. Only a genuine production generator (§PRODUCTION_GENERATORS) shows its real model."""
    gen = line.get("generator")
    if not gen:
        return []
    if gen in PRODUCTION_GENERATORS:
        out = [f"generator: {esc(gen)}"]
        model = line.get("model")
        if model:
            out.append(f"model: {esc(model)}")
        return out
    return ["voice: deterministic template (not a language model)"]


# ---------------------------------------------------------------------------
# Receipts strip + Daily Line panels
# ---------------------------------------------------------------------------
def _safe_http_url(url) -> str:
    """Return url only if it is an http(s) URL, else "". The corpus is external/mirrorable and thus
    poisonable — a citation with a javascript:/data: scheme would become a clickable XSS sink on a
    site that advertises zero JS. Whitelist the scheme before ever emitting an href. §Session-5."""
    u = str(url or "").strip()
    lo = u.lower()
    return u if (lo.startswith("http://") or lo.startswith("https://")) else ""


def _wayback_url(url: str, date: str | None) -> str:
    """A Wayback Machine capture link for a cited release. Member sites migrate CMSs and delete
    releases, so the live .gov link rots; the Wayback capture (nearest to the ingest date) survives.
    No capture is requested or checked here, so the link can miss. The data release holds the upstream
    mirror's current copy of the text, not the copy that was cited.
    §Session-8 (link rot)."""
    ts = "".join(ch for ch in str(date or "") if ch.isdigit())[:8] or "2"
    return f"https://web.archive.org/web/{ts}/{url}"


def _key_pattern(key: str) -> str:
    """A whitespace/apostrophe/punctuation-tolerant, case-insensitive regex for a cluster key's token
    sequence, so it matches the key however a source rendered it ('Trump administration's' vs the token
    key, or 'National Security, Department' where the tokenizer dropped the comma). Punctuation-tolerant
    between tokens so the highlight agrees with boilerplate.contains_gram (§4b P3)."""
    parts = []
    for t in (key or "").split():
        t = re.sub(r"['’]", "\x00", t)                 # protect apostrophes from re.escape
        parts.append(re.escape(t).replace("\x00", "['’]"))
    return r"[\s,;:.–—-]+".join(parts)        # space OR a token separator the tokenizer dropped


def _mark_key(quote: str, key: str) -> tuple[str, bool]:
    """Escape a receipt quote and wrap the cluster key where it appears, so a reader sees exactly the
    span that licensed the row (docs/19 §4b req 3). Returns (html, key_present). Matched on the RAW
    quote (then escaped per fragment) so the highlight survives casing/whitespace differences; if the
    key does not appear in this quote nothing is marked — an honest 'no false highlight'."""
    q = quote or ""
    if not key:
        return esc(q), False
    m = re.search(_key_pattern(key), q, flags=re.IGNORECASE)
    if not m:
        return esc(q), False
    return (esc(q[:m.start()]) + f'<mark class="keyspan">{esc(m.group(0))}</mark>' + esc(q[m.end():]), True)


def _testchip(label: str, state) -> str:
    """One receipt-test chip (docs/19 §4b req 3). state True -> passing (✓), False -> failing (✗),
    None -> a neutral count (no claim of pass/fail, e.g. how many shown quotes carry the phrase)."""
    cls = {True: "ok", False: "no", None: "info"}[state]
    mark = {True: "✓ ", False: "✗ ", None: ""}[state]
    return f'<span class="tchip {cls}">{mark}{esc(label)}</span>'


def _stored_claim_binding_fails(tp: dict, stat_tp: dict | None, day: str | None) -> bool:
    """Conservatively identify a provable pre-fix quote, support phrase, and receipt mismatch."""
    if not day or day > CLAIM_BINDING_FIX_DATE:
        return False
    if not isinstance(stat_tp, dict):
        # Shown in the list but never in the Daily Line's own figures: only its receipts can be judged.
        label = tp.get("label") or ""
        citations = [c for c in (tp.get("citations") or []) if isinstance(c, dict)][:3]
        return bool(label) and len(citations) >= 3 and not all(
            boilerplate.contains_gram(c.get("quote") or "", label) for c in citations)
    label = tp.get("label") or stat_tp.get("label") or ""
    quote = stat_tp.get("quote") or ""
    fragments = [f.get("text") for f in (tp.get("fragments") or [])
                 if isinstance(f, dict) and f.get("text")]
    citations = [c for c in (tp.get("citations") or []) if isinstance(c, dict)][:3]
    if not label or not quote or not fragments or len(citations) < 3:
        return False
    quote_bound = (boilerplate.contains_gram(quote, label)
                   and any(boilerplate.contains_gram(fragment, label)
                           and verify.is_verbatim(quote, fragment) for fragment in fragments))
    receipts_bound = all(boilerplate.contains_gram(c.get("quote") or "", label) for c in citations)
    return not (quote_bound and receipts_bound)


def _stat_claim_for(tp: dict, index: int, stat_tps: list[dict]) -> dict | None:
    """The stored stats row for one displayed claim: same claim id, else same label.

    The displayed list can be shorter than the stored one (a removed claim shifts the rest), so position
    alone put the July 14 correction note on the wrong Democratic claims. Position is used only for old
    rows that carry neither field."""
    for field in ("claim_id", "label"):
        if tp.get(field):
            for row in stat_tps:
                if row.get(field) == tp[field]:
                    return row
    if any(row.get("claim_id") or row.get("label") for row in stat_tps):
        return None
    return stat_tps[index] if index < len(stat_tps) else None


def claim_shortfall(tp: dict) -> str | None:
    """Why a stored claim misses today's three-office, three-link rule, or None when it does not."""
    offices = (tp.get("counts") or {}).get("offices")
    if isinstance(offices, int) and offices < config.SYNC_MIN_MEMBERS:
        return public_strings.CLAIM_TWO_OFFICES_NOTE.format(offices=offices)
    if not any(isinstance(c, dict) and _safe_http_url(c.get("url")) for c in tp.get("citations") or []):
        return public_strings.CLAIM_NO_LINKS_NOTE
    return None


def receipts_strip(party: str, talking_points: list, caucus: int | None = None, *,
                   stats_talking_points: list | None = None, day: str | None = None,
                   corrections_href: str = "methodology.html#corrections") -> str:
    """Build the receipts strip from a party's talking_points (the visual signature). `caucus` is the
    party's caucus size, so every count travels with its denominator ("10 of 263 · 3.8%")."""
    tps = [tp for tp in (talking_points or []) if isinstance(tp, dict)]
    if not tps:
        return ""
    rows = []
    stat_tps = [tp for tp in (stats_talking_points or []) if isinstance(tp, dict)]
    for tp_index, tp in enumerate(tps[:4]):
        count = tp.get("member_count")
        topics = tp.get("topics") or []
        topics_html = ""
        if topics:
            provenance = {
                row.get("topic_id"): row for row in (tp.get("topic_provenance") or [])
                if isinstance(row, dict)
            }
            topics_html = (
                '<div class="rtopics">'
                + " · ".join(
                    f'<span title="{esc((provenance.get(t) or {}).get("epistemic_label") or "classifier output")}">'
                    f'{topic_label(t)}</span>' for t in topics[:3]
                )
                + "</div>"
            )
        # "carried", not "said": a release can quote third parties (award presenters, bill text), so
        # the exact claim is that the phrase appeared IN these members' statements. Denominator travels
        # with the count so a peak never reads as typical. §Session-8.
        if isinstance(count, int):
            # S74-11: the share is computed (and refused) in one place; a refused share renders the
            # bare count with no fraction and no percentage.
            shared = denominators.office_share(count, caucus)
            frac = (f' <span class="faint">&middot; {esc(count)} of {esc(shared["eligible"])} '
                    f'({round(100 * shared["share"], 1)}%)</span>'
                    if shared["denominator_state"] == denominators.STATE_OK else "")
            counts = tp.get("counts") or {}
            if all(isinstance(counts.get(key), int) for key in ("offices", "publications", "families")):
                legacy_count = (
                    f'<span hidden aria-hidden="true"><span class="rcount">{esc(count)} '
                    f'members&rsquo;</span></span>'
                )
                count_html = (
                    f'{legacy_count}<span class="rcount">{esc(counts["offices"])} offices</span>'
                    f' &middot; {esc(counts["publications"])} publications'
                    f' &middot; {esc(counts["families"])} families carried{frac}'
                )
            else:
                count_html = f'<span class="rcount">{esc(count)} members&rsquo;</span> statements carried{frac}'
        else:
            count_html = "members&rsquo; statements carried"
        # Citation-or-silence made VISIBLE (Art. XII), quote BOUND to source (§Session-7 C-ii): each
        # row is one member's OWN verbatim quote next to their name and their .gov link, so a reader
        # can click and confirm that exact quote — never a decoupled quote/citation pair.
        key = tp.get("label", "")
        cites = [c for c in (tp.get("citations") or []) if isinstance(c, dict)]
        lis = []
        span_present = urls_present = 0
        for c in cites[:3]:
            nm = cited_member_name(c)
            pp, st = c.get("party"), c.get("state")
            suffix = f" ({esc(pp)}-{esc(st)})" if pp and st else (f" ({esc(st)})" if st else "")
            url = _safe_http_url(c.get("url"))
            if url:
                # source + an archival fallback (Wayback), so a rotted .gov link never dead-ends a
                # receipt; the quoted words themselves stay in the committed day record. §Session-8.
                urls_present += 1
                src = (f'<a href="{esc(url)}" rel="nofollow noopener">source</a> · '
                       f'<a href="{esc(_wayback_url(url, c.get("date")))}" rel="nofollow noopener">{public_strings.WAYBACK_LINK_LABEL}</a>')
            else:
                src = '<span class="faint">source</span>'
            q = c.get("quote")
            # docs/19 §4b req 3 — highlight the exact key span in the quote, so a reader sees precisely
            # what licensed the row. A quote may be a DIFFERENT attributable fragment of the same
            # statement, so absence of the span in this quote is honest, not a failure.
            if q:
                qh, present = _mark_key(q, key)
                span_present += 1 if present else 0
                qhtml = f'<div class="quote">{qh}</div>'
            else:
                qhtml = ""
            lis.append(
                f'<li>{qhtml}<div class="citemeta">{nm}{suffix} '
                f'<span class="faint">· {esc(c.get("date"))} ·</span> {src}</div></li>'
            )
        cites_html = ('<ul class="cites">' + "".join(lis) + "</ul>") if lis else ""
        # docs/19 §4b req 3 — a per-test breakdown, not one opaque "verified" badge: the key is a
        # message (admissible), >=SYNC_MIN distinct families carry it, each shown receipt links its
        # source, and the highlighted phrase is shown where a quote carries it. A reader sees which
        # test each row rests on rather than trusting an aggregate.
        shown = len(lis)
        admissible = not boilerplate.is_scaffold_key(key)
        # `member_count` is offices; the family chip reads the family count when the claim has one.
        families = (tp.get("counts") or {}).get("families")
        chip_text = f"{families} families" if isinstance(families, int) else f"{count} members"
        chip_count = families if isinstance(families, int) else count
        families_ok = (chip_count >= config.SYNC_MIN_MEMBERS) if isinstance(chip_count, int) else None
        sourced_ok = (urls_present == shown) if shown else None
        # docs/19 §4b req 3 (2nd pass) — the aggregate is a DERIVED CONJUNCTION: it is "verified" only
        # when every check is independently computed AND passes; ANY failed OR unavailable (None) check
        # makes it UNAVAILABLE, never a reduced-confidence "mostly verified". Then the per-test chips
        # below show exactly which test each row rests on — a reader never trusts an opaque badge.
        checks = [admissible, families_ok, sourced_ok]
        # Binary by design: "verified" iff every check passes; ANYTHING else (a failed OR an
        # unavailable check) is UNAVAILABLE — there is deliberately NO reduced-confidence middle state,
        # so the aggregate can never soft-pass. The per-test chips below show which check is at issue.
        agg = (_testchip("publication verified", True) if all(c is True for c in checks)
               else _testchip("verification unavailable", None))
        chips = [agg, _testchip("message key", admissible)]
        if isinstance(count, int):
            chips.append(_testchip(chip_text, families_ok))
        if shown:
            chips.append(_testchip(f"phrase shown {span_present}/{shown}", None))
            chips.append(_testchip(f"sourced {urls_present}/{shown}", sourced_ok))
        tests_html = f'<div class="rtests">{"".join(chips)}</div>'
        correction_html = ""
        stat_tp = _stat_claim_for(tp, tp_index, stat_tps)
        if _stored_claim_binding_fails(tp, stat_tp, day):
            correction_html = (
                '<p class="claim-correction"><strong>Correction:</strong> The number, the quote and the '
                'sources stored for this claim do not all belong to the same phrase, because an earlier '
                'fault joined unrelated statements, so the count may be wrong. '
                f'The fault was corrected on {esc(CLAIM_BINDING_FIX_DATE)}. '
                f'<a href="{esc(corrections_href)}">See the corrections log.</a></p>'
            )
        shortfall = claim_shortfall(tp)
        if shortfall:
            correction_html += f'<p class="claim-shortfall"><strong>Note:</strong> {esc(shortfall)}</p>'
        more_html = ""
        if isinstance(count, int) and count > len(lis) and lis:
            more_html = f'<div class="rmore"><small>showing {len(lis)} of {esc(count)} members</small></div>'
        # Fallback for historical days assembled before per-citation quotes existed: render the
        # verbatim fragment quotes so NO talking point ever renders empty receipts. §Session-7 (#7).
        if not lis:
            frags = [f for f in (tp.get("fragments") or []) if isinstance(f, dict) and f.get("text")]
            cites_html = "".join(f'<div class="quote">{esc(f.get("text"))}</div>' for f in frags[:2])
        rows.append(
            f'<div class="receipt"><div class="rhead">{count_html}</div>'
            f'{tests_html}{correction_html}{topics_html}{cites_html}{more_html}</div>'
        )
    return (
        '<div class="receipts"><div class="rlabel">Receipts</div>'
        + "".join(rows)
        + "</div>"
    )


def daily_line_panel(party: str, day_data, caucus: int | None = None) -> str:
    # Render-time correction, BEFORE anything is rendered: privacy_correct_line drops both suppressed
    # (Art. XIII) AND connective/attribution scaffold (docs/19 §4b) talking points, and re-derives the
    # composite from the surviving set so the PROSE never narrates a phrase whose receipt was removed.
    line, tps, pstate, wcause = corrected_line(party, day_data)

    who = f'<div class="who">{esc(PARTY_NAME.get(party, party))}</div>'
    raw_line = line if isinstance(line, dict) else None
    stats = (raw_line or {}).get("stats") or {}
    lead = (raw_line or {}).get("measurement_lead") or distill.measurement_lead(
        party, day_data.get("day") or "unknown day", stats.get("statements")
    )
    # The stored record is never rewritten, so a line stored with its publication count stated as a
    # member count is restated here, marked corrected, and says so in the card.
    composite, unit_restated = distill.restate_legacy_count(
        ((raw_line or {}).get("structured_output") or {}).get("composite")
        or (raw_line or {}).get("composite") or "", stats)
    state = distill.state_for_line(raw_line, corrected=pstate != "clean" or unit_restated)
    if pstate == "withheld" and (wcause or {}).get("cause") == "verifier":
        # S74-15 P4b: a line withheld because its text failed the verifier is in that state, not
        # "corrected" (2026-09-16 R printed "corrected" over a withheld line).
        state = "withheld_verifier_failure"
    lead_html = f'<p class="measurement-lead">{esc(lead)}</p>'
    state_html = f'<div class="composite-state">Composite state: <code>{esc(state)}</code></div>'
    if pstate == "withheld" and (wcause or {}).get("cause") != "privacy":
        # S74-15 P4b: a withholding that is not a privacy withholding states its recorded reason,
        # from the same function as the banner, never the privacy-floor paragraph below.
        why = "; ".join(composite_reasons(party, day_data))
        return (
            f'<div class="line {esc(party)}">{who}'
            f'{lead_html}{state_html}'
            f'<p class="composite muted">{esc(why)}. The underlying record of what members said is '
            f'retained unaltered.</p>'
            f'</div>'
        )
    if pstate == "withheld":
        return (
            f'<div class="line {esc(party)}">{who}'
            f'{lead_html}{state_html}'
            f'<p class="composite muted">This Daily Line is <strong>withheld under the privacy '
            f'floor</strong>: the phrases it would have been composed from name a private '
            f'individual. OnScript measures elected officials&rsquo; public statements and never '
            f'publishes a private citizen as a data point. The underlying record of what members '
            f'said is retained unaltered; only this instrument&rsquo;s ranking of it is withheld.</p>'
            f'</div>'
        )
    if not isinstance(line, dict):
        return (
            f'<div class="line {esc(party)}">{who}'
            f'{lead_html}{state_html}'
            f'<p class="composite muted">No Daily Line was generated for this day. '
            f'The deterministic phrase engine still ran — see the synchronized phrases below.</p></div>'
        )
    flags = []
    flags += _voice_flags(line)
    if line.get("quiet"):
        flags.append("quiet day")
    if line.get("fallback"):
        flags.append("fallback")
    ver = line.get("verifier") or {}
    if ver.get("checked"):
        flags.append("verifier: passed" if ver.get("passed") else "verifier: FAILED")
    flags_html = f'<div class="metaflags">{" · ".join(flags)}</div>' if flags else ""

    # In-card composite disclaimer (A3): a cropped screenshot of a single card must carry its own
    # "this is a composite, not a member quote" caption — the composite is machine-written; only the
    # quoted spans in the receipts are verbatim.
    cnote = ('<p class="cnote">A composite voice, machine-composed from the day&rsquo;s measured '
             'phrases. No member spoke these exact sentences; the quoted spans are verbatim (see receipts).</p>')
    if unit_restated:
        cnote = f'<p class="cnote">{esc(public_strings.COUNT_UNIT_CORRECTION_NOTE)}</p>' + cnote

    cnote = first_use_note(composite, stats) + cnote

    # Zero-cluster honesty (A2): a party with statements but no published talking points has nothing
    # to cite — say so, so the "every talking point is citation-backed" promise is never contradicted
    # by a receipt-free card.
    stats = line.get("stats") or {}
    stats_tps = (stats.get("selected_claims") if "selected_claims" in stats
                 else stats.get("talking_points") or [])
    selected_ids = {row.get("claim_id") for row in stats_tps if isinstance(row, dict)}
    if selected_ids:
        tps = [row for row in (tps or []) if row.get("claim_id") in selected_ids]
    body_tail = receipts_strip(
        party, tps, caucus=caucus, stats_talking_points=stats_tps,
        day=day_data.get("day"), corrections_href="../methodology.html#corrections",
    )
    if not [t for t in (tps or []) if isinstance(t, dict)]:
        # "Nothing cleared the threshold" is a measured ABSENCE claim, and stating it when the list was
        # emptied by OUR OWN filter — privacy or the docs/19 §4b scaffold gate — is a fabricated silence
        # finding authored by the fix (Art. II). Each reason gets its own honest message.
        if pstate == "readmitted":
            body_tail = ('<p class="nocite">This day&rsquo;s talking points were bound by connective or '
                         'attribution phrasing rather than a shared message, and have been removed '
                         '&mdash; nothing to cite here. See the corrections log.</p>')
        elif pstate == "reclassified":
            body_tail = ('<p class="nocite">No measured phrase met the current message-eligibility '
                         'standard today &mdash; nothing to cite.</p>')
        elif pstate != "clean":     # privacy withheld / recomposed
            body_tail = ('<p class="nocite">Talking points for this day are withheld under the privacy '
                         'floor &mdash; nothing to cite here.</p>')
        else:
            body_tail = (f'<p class="nocite">No talking point cleared the {config.SYNC_MIN_MEMBERS}-member '
                         f'threshold today &mdash; nothing to cite.</p>')

    shared_names = stats.get("shared_nomenclature") or []
    if shared_names:
        items = "".join(
            f'<li>{esc(row.get("label"))} <span class="faint">shared nomenclature, not a '
            f'message finding</span></li>' for row in shared_names
        )
        body_tail += f'<div class="receipts"><div class="rlabel">Shared nomenclature</div><ul>{items}</ul></div>'

    return (
        f'<div class="line {esc(party)}">{who}'
        f'{lead_html}{state_html}'
        f'<p class="composite">{esc(composite)}</p>'
        f'{cnote}'
        f'{flags_html}'
        f'{body_tail}'
        f'</div>'
    )


def first_use_note(composite: str, stats: dict) -> str:
    """Under a stored line that names a first office: what the older releases we hold say about it. The
    stored record is never rewritten; a phrase checked and found in none of them needs no note."""
    phrase = (stats.get("top_phrase") or {}).get("text")
    if not phrase or not earlier_use.claims_origin(composite, {"text": phrase}):
        return ""
    found = earlier_use.lookup(phrase)
    if found["state"] == earlier_use.NONE:
        return ""
    held = earlier_use.held_sentence(found) or public_strings.EARLIER_USE_UNCHECKED
    return f'<p class="cnote">{esc(public_strings.FIRST_USE_LINE_NOTE)} {esc(held)}</p>'


# ---------------------------------------------------------------------------
# Top synchronized phrases table (with sparklines)
# ---------------------------------------------------------------------------
def _series_last_present(series, k=14):
    """Return the last k present-day rows (chronological) from a phrase series."""
    rows = [r for r in (series or []) if isinstance(r, dict) and r.get("day")]
    return rows[-k:]


def _nomenclature_chip(verdict) -> str:
    """docs/19 §2b — the display-time nomenclature marker. Rendered ONLY when a row carries a verdict,
    which happens ONLY when FEATURES["nomenclature_tags"] is on and nomenclature.tag() ran at render
    time. The tag NEVER deletes a row (docs/16 §7): it labels an official name so a reader can see that
    a bill title / committee name is not a coordinated message. Every tag cites the official record
    that licensed it."""
    if not isinstance(verdict, dict):
        return ""
    lane = verdict.get("lane")
    cite = verdict.get("cite") or ""
    if lane == "committee":
        label, cite_txt = "committee name", cite.split(":", 1)[-1]
    else:
        label, cite_txt = "official name", cite.upper()
    tip = (f"Official {'committee' if lane == 'committee' else 'bill'} name, not a coordinated "
           f"message — cites {cite} (nomenclature ratio {verdict.get('ratio')}).")
    body = esc(label) + (f" · {esc(cite_txt)}" if cite_txt else "")
    return f' <span class="nomtag" title="{esc(tip)}">{body}</span>'


def sync_table(day_data, slugs_with_pages, depth: int) -> str:
    ts = [r for r in (day_data.get("top_synchronized") or []) if isinstance(r, dict)]
    # Re-apply the CURRENT near-dup collapse at render time, so already-built (historical) day pages
    # reflect the latest merge rules without re-running the engine — the display-time refresh pattern.
    ts = build.collapse_and_rank(ts, k=20)
    ts = [
        row for row in ts
        if eligibility.classify_phrase(
            row.get("ngram") or "", day=day_data.get("day"),
            family_count=row.get("family_count"),
        )["surface_class"] != "unknown"
    ]
    # docs/19 §2b — nomenclature display-time tag, DARK until FEATURES["nomenclature_tags"]. Render-time
    # only + flag-gated: with the flag OFF this is a no-op and the page is byte-identical (docs/19 §3.4
    # golden); with it ON, every historical page gains the tag with no ledger rebuild. Tag COPIES (never
    # the caller's stored rows) so a dark render can never see a stale key from a live one, and gate the
    # chip on the same flag — belt and suspenders on "flag off => zero bytes". tag() NEVER drops a row.
    show_nom = config.feature_on("nomenclature_tags") and bool(day_data.get("day"))
    if show_nom:
        ts = [dict(r) for r in ts]
        nomenclature.tag(ts, congress=util.congress_for_date(day_data["day"]))
    if not ts:
        return '<p class="muted">No synchronized phrases recorded for this day.</p>'
    root = "../" * depth
    head = (
        "<tr><th>Phrase</th><th>Party</th><th class='num'>Peak</th>"
        "<th class='num'>D</th><th class='num'>R</th><th class='num'>Velocity</th>"
        f"<th>{public_strings.FIRST_DAY_LABEL}</th><th>14-day trend</th></tr>"
    )
    body = []
    for r in ts[:20]:
        if r.get("offices", config.SYNC_MIN_MEMBERS) < config.SYNC_MIN_MEMBERS:
            continue      # three releases, but fewer than three offices
        ngram = r.get("ngram", "")
        slug = r.get("slug", "")
        party = r.get("party", "")
        # Offices where the record carries them (from 2026-12-24); older records hold ledger units only.
        counts = r.get("office_counts") or r.get("counts") or {}
        peak = r.get("offices", r.get("day_peak"))
        vel = r.get("velocity")
        fs = r.get("first_seen") or {}
        fs_date = fs.get("date", "")

        # sparkline from the row's own 14-day series (carried by build.top_synchronized), colored by
        # the phrase's leading party — EVERY row gets a trend, not just phrases with a detail page.
        series = [int(v) for v in (r.get("series") or []) if v is not None]
        spark = sparkline_svg(series, party=party) if len(series) >= 2 else '<span class="faint">—</span>'

        if slug in slugs_with_pages:
            phrase_cell = f'<a href="{root}phrases/{esc(slug)}.html">{esc(ngram)}</a>'
        else:
            phrase_cell = esc(ngram)
        if show_nom:
            phrase_cell += _nomenclature_chip(r.get("nomenclature"))

        vel_txt = f"{vel:.1f}" if isinstance(vel, (int, float)) else esc(vel)
        body.append(
            f"<tr><td>{phrase_cell}</td>"
            f'<td><span class="pill {esc(party)}">{esc(party)}</span></td>'
            f'<td class="num">{esc(peak)}</td>'
            f'<td class="num">{esc(counts.get("D", 0))}</td>'
            f'<td class="num">{esc(counts.get("R", 0))}</td>'
            f'<td class="num">{esc(vel_txt)}</td>'
            f'<td class="muted"><small>{esc(fs_date)}</small></td>'
            f"<td>{spark}</td></tr>"
        )
    return (
        '<div class="scroll"><table>'
        f"<thead>{head}</thead><tbody>{''.join(body)}</tbody></table></div>"
    )


# ---------------------------------------------------------------------------
# The Today / per-day view (shared)
# ---------------------------------------------------------------------------
def phrase_search_index() -> list[dict]:
    """The client-side search index: one compact row per phrase that HAS a page.

    Scoped to real pages on purpose. The ledger holds ~2.8M n-grams and cannot be shipped to a
    browser; every row here resolves to a page a reader can actually open, so the search can never
    offer a result that 404s. Keys are one letter because this ships inside the HTML."""
    rows = []
    pdir = DERIVED / "phrases"
    if not pdir.exists():
        return rows
    for p in sorted(pdir.glob("*.json")):
        if p.stem == "top":
            continue
        d = _load_json(p)
        # Mirrors the phrase-page loop's guard below. A malformed phrase JSON (a list, a bare
        # string) must skip ONE row, never crash build_site: the page loop already fails soft, so
        # without this the index is the only place a single bad file takes the whole site down.
        if not isinstance(d, dict):
            continue
        ngram = d.get("ngram")
        if not ngram:
            continue
        # Art. XIII: dark today (FEATURES["phrase_search"]), but this globs the same JSONs and would
        # ship a client-side name-lookup payload the instant the flag flips.
        if privacy.is_suppressed(ngram):
            continue
        window = public_phrase_window(d)
        if not window["series"] or d.get("no_longer_tracked"):
            continue            # the page stays reachable by its address; its count is from earlier rules
        slug = d.get("slug") or p.stem
        over = evidence_over_peak(slug, window["peak_units"])
        row = {"q": ngram, "s": slug, "p": over["count"] if over else _num(window["peak_units"]),
               "f": window["first_day"]}
        if over:
            row["e"] = 1            # p is the receipts' count: a floor, not the record's peak
        if earlier_use.lookup(ngram)["state"] == earlier_use.HELD:
            row["b"] = 1            # an older release we hold carries it, so f is not a first use
        rows.append(row)
    rows.sort(key=lambda r: (-r["p"], r["q"]))
    return rows


# Matching only: no page, no state. tests/test_phrase_search.py runs this same text in node.
PHRASE_MATCH_JS = r"""
  // Reads what was typed the way the phrases were cut from releases: lower case, one apostrophe, and every
  // other mark a space. `gap` is what a hyphen becomes.
  function fold(text, gap) {
    return text.toLowerCase().replace(/[\u2018\u2019\u02bc\u2032`\u00b4]/g, "'")
      .replace(/[\u2010-\u2015\u2212]/g, "-").replace(/([a-z0-9])-(?=[a-z0-9])/g, "$1" + gap)
      .replace(/[^a-z0-9']+/g, " ").replace(/(^|[^a-z0-9])'+|'+(?![a-z0-9])/g, "$1").trim();
  }
  function prepare(phrase) {
    var keys = [phrase.toLowerCase()];
    ["", " "].forEach(function (gap) { var k = fold(phrase, gap); keys.push(k, k.replace(/'/g, "")); });
    return keys;
  }
  // An apostrophe that was typed has to be there; one that was left out does not matter.
  function matches(keys, typed) {
    if (keys[0].indexOf(typed.toLowerCase()) !== -1) return true;
    return ["", " "].some(function (gap, i) {
      var t = fold(typed, gap);
      return t !== "" && keys[1 + 2 * i + (t.indexOf("'") < 0 ? 1 : 0)].indexOf(t) !== -1;
    });
  }
"""


def phrase_search_body(rows: list[dict], members: str = "") -> str:
    """Phrase search (1.7b) — dark until FEATURES["phrase_search"].

    The site is STATIC (no server, no query endpoint), so search is a prebuilt index filtered in the
    browser. The index is embedded rather than fetched: it works with the page, needs no second
    request, and cannot half-load.

    Two safety rules, both load-bearing because every phrase is UNTRUSTED text lifted from a press
    release: the JSON is embedded with "<" escaped so no phrase can close the <script> element early,
    and results are built with textContent/createElement — never innerHTML — so a phrase is always
    rendered as text and never as markup.

    `members` is pipeline/member_search.py's section, or "" while FEATURES["member_search"] is dark."""
    payload = json.dumps(rows, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    if members:
        head = f"""<h1>Search</h1>
<p class="subhead">Find a member of Congress, or a phrase. What you type stays in your browser. We do not send
it, store it or log it.</p>
<p>On this page: <a href="#members">Members</a> &middot; <a href="#phrases">Phrases</a></p>
{members}
<section aria-labelledby="phrases">
<h2 id="phrases">Phrases</h2>
<p>Search every phrase with a tracked page"""
        stays, tail = "", "\n</section>"
    else:
        head = """<h1>Phrase search</h1>
<p class="subhead">Search every phrase with a tracked page"""
        stays, tail = " What you type stays in your browser. We do not send it, store it or log it.", ""
    return f"""{head} &mdash; {len(rows)} of them. Each result opens
that phrase&rsquo;s adoption curve since January 2025 and says whether older releases we hold used it; where at least three distinct offices
can be grounded, the page also carries peak-day source receipts.{stays}</p>
<p class="muted"><small>This searches phrases we have built pages for, not the full n-gram ledger:
a page starts when a phrase ranks in a day&rsquo;s table, and at least three members of one party
must have used it that day. We withhold common wording, titles and private names, and we leave out phrases whose counts came
from earlier rules. The search gives the same answer for all of these and does not say which one applies. So a
phrase being absent here does not mean that nobody said it, or that few did.</small></p>
<noscript><p class="banner">Phrase search needs scripts, and they are off. You can still read the
<a href="index.html">tracked phrases</a> and the <a href="../day/index.html">table for each day</a>.</p></noscript>
<label for="q">Phrase, or part of one</label>
<input id="q" type="search" placeholder="Try: rule of law" autocomplete="off" aria-describedby="count"
       style="width:100%; padding:10px 12px; font-size:16px; border:1px solid var(--faint); border-radius:6px; background:transparent; color:var(--ink)">
<p class="muted" id="count" role="status" style="margin-top:10px"></p>
<div id="results" role="list"></div>
<script id="phrase-index" type="application/json">{payload}</script>
<script>
(function () {{{PHRASE_MATCH_JS}
  var rows = JSON.parse(document.getElementById("phrase-index").textContent);
  rows.forEach(function (r) {{ r.k = prepare(r.q); }});
  var q = document.getElementById("q"), out = document.getElementById("results"), cnt = document.getElementById("count");
  var LIMIT = 50;
  function render() {{
    var term = q.value.trim();
    var hits = term ? rows.filter(function (r) {{ return matches(r.k, term); }}) : rows;
    out.textContent = "";
    cnt.textContent = !term
      ? rows.length + " tracked phrases \\u00B7 showing the " + Math.min(LIMIT, rows.length) + " most synchronized"
      : !hits.length
      ? "\\u201C" + term + "\\u201D is not among the phrases we track. That does not mean that nobody said it."
      : hits.length + " phrase" + (hits.length === 1 ? "" : "s") + " matching \\u201C" + term + "\\u201D"
        + (hits.length > LIMIT ? " \\u00B7 showing the first " + LIMIT : "");
    hits.slice(0, LIMIT).forEach(function (r) {{
      var d = document.createElement("div");
      d.className = "receipt";
      d.setAttribute("role", "listitem");
      var a = document.createElement("a");
      a.href = r.s + ".html";
      a.textContent = r.q;                      // textContent: a phrase is text, never markup
      var meta = document.createElement("div");
      meta.className = "rhead";
      meta.textContent = (r.e ? "at least " + r.p + " source units in one day" : "peak " + r.p + " independent sources")
        + (r.f ? " \\u00B7 first day since January 2025: " + r.f : "") + (r.b ? " \\u00B7 also used before 2025" : "");
      d.appendChild(a); d.appendChild(meta); out.appendChild(d);
    }});
  }}
  q.addEventListener("input", render);
  render();
}})();
</script>{tail}"""


_SPEECH_VERB = re.compile(r"(?i)^(said|says|saying|stated|added|noted)$")
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9.’'\-]*")
# Words that open a capitalized run without naming a speaker: pronouns, articles, and titles.
_NOT_A_SPEAKER = frozenset({
    "he", "she", "they", "we", "i", "it", "the", "a", "an", "this", "that", "his", "her", "our",
    "rep", "rep.", "representative", "sen", "sen.", "senator", "congressman", "congresswoman",
    "chairman", "chairwoman", "chair", "ranking", "member", "leader", "whip", "speaker", "president",
    "governor", "mr", "mr.", "mrs", "mrs.", "ms", "ms.", "dr", "dr.",
})
_NAME_SUFFIXES = frozenset({"jr", "jr.", "sr", "sr.", "ii", "iii", "iv"})
DUET_SPEAKER_WINDOW = 12   # words searched back from a speech verb for its speaker


def _duet_member_bioguide(cite: dict) -> str | None:
    """The cite's office: its stored bioguide, a raw bioguide stored as the label, or the roster
    name the ledger's own person-span screen resolves (privacy._roster_names)."""
    member = str(cite.get("member") or "").strip()
    if cite.get("bioguide"):
        return str(cite["bioguide"])
    if _BIOGUIDE.fullmatch(member):
        return member
    return privacy._roster_names().get(privacy._normalized_words(member))


def duet_member_label(cite: dict) -> str:
    """S74-15 P3a: a duet side's member through the hardened label path (member_name), so a stored
    raw bioguide (four quotes, e.g. 2026-09-24 and 09-30) never renders as a name. HTML-escaped."""
    member = str(cite.get("member") or "").strip()
    return member_name(_duet_member_bioguide(cite), member or None, include_suffix=False)


def _surname(cite: dict) -> str | None:
    member = str(cite.get("member") or "").strip()
    if _BIOGUIDE.fullmatch(member):
        entry = ROSTER.get(member) if isinstance(ROSTER, dict) else None
        member = (entry or {}).get("name") or ""
    words = [w.strip(".,").lower() for w in member.split() if w.strip(".,").lower() not in _NAME_SUFFIXES]
    return words[-1] if words else None


def duet_quote_is_other_speaker(quote: str, member: str | dict) -> bool:
    """S74-15 P3c, the rule in one sentence: a quote is another speaker's when the nearest run of
    capitalized words before a speech verb (said, says, saying, stated, added, noted), ignoring
    pronouns, articles and titles, does not contain the member's surname. A member whose surname is
    unknown is never judged by this rule."""
    cite = member if isinstance(member, dict) else {"member": member}
    surname = _surname(cite)
    if not surname:
        return False
    words = [m.group(0) for m in _WORD.finditer(quote or "")]
    for v, word in enumerate(words):
        if not _SPEECH_VERB.match(word.rstrip(".")):
            continue
        run: list[str] = []
        for w in reversed(words[max(0, v - DUET_SPEAKER_WINDOW):v]):
            low = w.lower().rstrip(".").replace("’s", "").replace("'s", "")
            if w[0].isupper() and low not in _NOT_A_SPEAKER:
                run.append(low)
            elif w[0].isupper() and run:
                continue                    # a title inside the run ("Senator Britt")
            elif run:
                break                       # the nearest run has ended
        if run and surname not in run:
            return True
    return False


_DUET_TITLES = frozenset(privacy._TITLE_TOKENS | {"chairman", "chairwoman", "leader", "whip",
                                                  "speaker", "ranking", "member", "u.s", "us",
                                                  "united", "states", "house", "democratic",
                                                  "republican", "minority", "majority"})
_DUET_INDEX: dict = {}


def _duet_name_index(congress: int):
    if congress not in _DUET_INDEX:
        _DUET_INDEX[congress] = nomenclature.load_index(congress)
    return _DUET_INDEX[congress]


def duet_span_resolved(span: str, quote: str, day: str | None) -> bool:
    """S74-17 D (R-74.24): a quarantined span the duet may show because a public record resolves it.
    Exactly two resolutions, both external party-blind records: the span, titles stripped, is a seated
    or former member's full name in the roster, or a title plus the surname of a roster member whose
    given name or title accompanies it; or the span lies inside a bill or committee name the name
    index finds in the quote (nomenclature.name_spans). Anything else, including every place,
    office and organisation run a keyword list could guess, stays withheld. A private (admitted)
    span is never resolved here."""
    words = privacy._normalized_words(span)
    bare = tuple(w for w in words if w.rstrip(".") not in _DUET_TITLES)
    names = privacy._roster_names(ROSTER if isinstance(ROSTER, dict) else {})
    if (bare and bare in names) or words in names:
        return True
    if bare and len(bare) < len(words):
        # A title plus a surname ("Senator Britt", "Chairman Garbarino") resolves when that surname
        # belongs to a roster member; a title is what makes the reference official (privacy.py).
        if any(n[-1] == bare[-1] and (len(bare) == 1 or n[0] == bare[0]) for n in names):
            return True
    congress = util.congress_for_date(day) if day else None
    if not congress:
        return False
    toks = nomenclature._toks(quote)
    stoks = nomenclature._toks(span)
    if not stoks:
        return False
    runs = nomenclature.name_spans(toks, _duet_name_index(int(congress)))
    n = len(stoks)
    return any(toks[i:i + n] == stoks and any(r0 <= i and i + n - 1 <= r1 for r0, r1, _c in runs)
               for i in range(len(toks) - n + 1))


def duet_quote_withheld(cite: dict) -> str | None:
    """Why a duet quote is not shown, or None. Render time only; stored records are never rewritten.

    "person_span" (ruling R-74.19, Art. XIII): the quote carries a private span, or a quarantined
    (non-official) person span under privacy.person_spans that no public record resolves
    (duet_span_resolved, S74-17 D). "other_speaker" (S74-15 P3c): duet_quote_is_other_speaker."""
    quote = cite.get("quote") or ""
    author = _duet_member_bioguide(cite)
    spans = privacy.person_spans(quote, statement={"member": {"bioguide": author}})
    for s in spans:
        if s["classification"] == "private":
            return "person_span"
        if s["classification"] == "quarantine" and not duet_span_resolved(
                quote[s["start_char"]:s["end_char"]], quote, cite.get("date")):
            return "person_span"
    if duet_quote_is_other_speaker(quote, cite):
        return "other_speaker"
    return None


def duet_panel(day_data, depth: int = 0) -> str:
    """1.7a The Duet — the same phrase, both parties, the same day, side by side.

    Renders NOTHING unless FEATURES["duet"] is on (build dark / release by gate). Two rules the markup
    enforces:
      * the PHRASE is printed unquoted — it is a code-computed ledger n-gram, and quoting it would
        attribute a computed string to a member (HIGH-1; the same rule P2 v1.2 carries for the voice);
      * each side's sentence is that member's OWN verbatim words, next to their name and .gov link, so
        a reader can click through and confirm it.

    We describe what the phrase IS (both parties used it) and never what it MEANS. The exhibit's whole
    argument is the two columns; any adjective we added would be us, not the record."""
    if not config.feature_on("duet"):
        return ""
    duets = [d for d in (day_data.get("duets") or []) if isinstance(d, dict)]
    # Art. XIII, at SENTENCE level and not just on the phrase: a duet renders each member's whole
    # quoted sentence, which can carry a private name the duet phrase itself does not. Drop the whole
    # duet rather than a side — a one-sided duet is not a duet, and dropping one side's receipts
    # would publish an asymmetric cross-party claim.
    duets = [d for d in duets if not privacy.is_suppressed(d.get("ngram") or "")
             and not any(privacy.is_suppressed((c or {}).get("quote") or "")
                         for p in ("D", "R")
                         for c in ((d.get("sides") or {}).get(p) or []) if isinstance(c, dict))]
    # R-74.19 and S74-15 P3c, at render time: a withheld quote leaves its side; a duet with an empty
    # side does not render (a one-sided duet is not a duet).
    shown = []
    for d in duets:
        sides = {p: [c for c in ((d.get("sides") or {}).get(p) or [])
                     if isinstance(c, dict) and duet_quote_withheld(c) is None]
                 for p in ("D", "R")}
        if all(sides.values()):
            shown.append({**d, "sides": sides})
    duets = shown
    if not duets:
        return ""
    out = ["<h2>The Duet</h2>",
           '<p class="subhead">Phrases that three or more members of <em>each</em> party used on this '
           'day &mdash; the same words, from both sides. Each quote is that member&rsquo;s own '
           'sentence; read them next to each other and draw your own conclusion.</p>']
    for d in duets:
        counts = d.get("counts") or {}
        out.append('<div class="duet">')
        out.append(
            f'<div class="duet-head"><span class="duet-phrase">{esc(d.get("ngram"))}</span>'
            f'<span class="faint">&nbsp;&middot;&nbsp;{esc(_num(counts.get("D")))} D &amp; '
            f'{esc(_num(counts.get("R")))} R members</span></div>'
        )
        out.append('<div class="lines">')
        for party in ("D", "R"):
            cites = [c for c in ((d.get("sides") or {}).get(party) or []) if isinstance(c, dict)]
            col = [f'<div class="line {party}"><div class="rlabel"><span class="pill {party}">{party}</span></div>']
            for c in cites:
                nm = duet_member_label(c)
                pp, st = c.get("party"), c.get("state")
                suffix = f" ({esc(pp)}-{esc(st)})" if pp and st else ""
                url = _safe_http_url(c.get("url"))
                src = (f' &middot; <a href="{esc(url)}" rel="nofollow noopener">source</a>'
                       f' &middot; <a href="{esc(_wayback_url(url, c.get("date")))}" rel="nofollow noopener">{public_strings.WAYBACK_LINK_LABEL}</a>'
                       if url else "")
                col.append(f'<div class="receipt"><div class="rhead">{nm}{suffix}{src}</div>'
                           f'<div class="quote">{esc(c.get("quote"))}</div></div>')
            col.append("</div>")
            out.append("".join(col))
        out.append("</div></div>")
    return "".join(out)


def party_rows(day_data: dict, party: str) -> list[dict]:
    """The rows `party`'s column prints on the day page. The feed counts these same rows."""
    by_party = day_data.get("sync_by_party")
    rows = by_party.get(party) if isinstance(by_party, dict) else None
    if rows is None:
        pooled = build.collapse_and_rank(
            [r for r in (day_data.get("top_synchronized") or []) if isinstance(r, dict)], k=10_000)
        rows = sorted((r for r in pooled if (r.get("counts") or {}).get(party, 0) >= config.SYNC_MIN_MEMBERS),
                      key=lambda r: (r.get("counts") or {}).get(party, 0), reverse=True)[:10]
    out = []
    for r in privacy.filter_rows([r for r in rows if isinstance(r, dict)])[0]:
        classified = eligibility.classify_phrase(
            r.get("ngram") or "", family_count=(r.get("family_counts") or {}).get(party),
        )
        if classified["surface_class"] == "unknown":
            continue
        if "office_counts" in r and (r["office_counts"] or {}).get(party, 0) < config.SYNC_MIN_MEMBERS:
            continue
        out.append(r)
    return out


def _party_column(party, rows, slugs_with_pages, depth, caucus_size) -> str:
    """One party's column for the per-party synchronized-phrase display (R3). Each row is that party's
    OWN member count for the phrase, with the caucus denominator so a raw count never reads as a rate."""
    root = "../" * depth
    lis = []
    for r in rows:
        ngram, slug = r.get("ngram", ""), r.get("slug", "")
        cnt = (r.get("office_counts") or r.get("counts") or {}).get(party, 0)
        shared = denominators.office_share(cnt, caucus_size)
        denom = (f' <span class="faint">of {esc(shared["eligible"])} ({round(100 * shared["share"], 1)}%)</span>'
                 if shared["denominator_state"] == denominators.STATE_OK else "")
        cell = (f'<a href="{root}phrases/{esc(slug)}.html">{esc(ngram)}</a>'
                if slug in slugs_with_pages else esc(ngram))
        series = [int(v) for v in (r.get("series") or []) if v is not None]
        spark = sparkline_svg(series, party=party) if len(series) >= 2 else ""
        lis.append(f'<li><span class="pcount">{esc(cnt)}</span>{denom} {cell} {spark}</li>')
    body = "".join(lis) or '<li class="muted">No phrase reached the threshold for this party today.</li>'
    return (f'<div class="pcol"><h3><span class="pill {esc(party)}">{esc(party)}</span> '
            f'repeated phrases</h3><ol class="pcol-list">{body}</ol></div>')


def party_columns_table(day_data, slugs_with_pages, depth, caucus) -> str:
    """R3 / #146 — per-party side-by-side columns: each party's OWN top-k synchronized phrases, ranked by
    that party's member count, each row with its N-of-caucus denominator. Removes the pooled
    rank-and-truncate artifact (the larger caucus structurally filling a single table). SYNC_MIN
    untouched. Uses the build-time `sync_by_party`; falls back to deriving per-party top-k from the
    stored pooled top_synchronized for historical days written before it existed."""
    cols = [_party_column(p, party_rows(day_data, p), slugs_with_pages, depth, (caucus or {}).get(p))
            for p in config.COMPOSITE_PARTIES]
    root = "../" * depth
    # TR-120: the sentence states what the rows carry. Past the roster horizon (or on a day with no
    # audit) _party_column prints bare counts, and this line used to promise a denominator anyway.
    carried = all(isinstance((caucus or {}).get(p), int) for p in config.COMPOSITE_PARTIES)
    basis = ("every count travels with its caucus denominator" if carried
             else public_strings.NO_DENOMINATOR_CLAUSE)
    return ('<p class="subhead">Each party&rsquo;s own most-synchronized phrases, ranked within the '
            'party so the larger caucus can&rsquo;t fill the table — '
            f'{esc(basis)}.</p><div class="pcols">{"".join(cols)}</div>'
            # S67-6. Two columns side by side invite a reader to compare their row counts, which is
            # a comparison of caucus sizes wearing a coordination costume. The note says where the
            # volume question is actually answered.
            f'<p class="muted"><small>{esc(public_strings.PARTY_IMBALANCE_NOTE)} '
            f'See the <a href="{root}methodology.html">nightly symmetry audit</a>.</small></p>')


def participation_panel(day_data: dict) -> str:
    """Render the three unit-safe participation measures when a day carries them."""
    source = day_data.get("participation") or {}
    columns = []
    for party in config.COMPOSITE_PARTIES:
        party_row = source.get(party) or {}
        measures = party_row.get("measures") or {}
        rows = []
        for key in ("office_participation", "publication_participation", "family_participation"):
            measure = measures.get(key) or {}
            required = ("label", "numerator", "numerator_unit", "denominator",
                        "denominator_unit", "window", "method_version")
            if not all(field in measure for field in required):
                continue
            rows.append(
                f'<li><strong>{esc(measure["label"])}</strong>: '
                f'{esc(measure["numerator"])} {esc(measure["numerator_unit"])} of '
                f'{esc(measure["denominator"])} {esc(measure["denominator_unit"])}. '
                f'<span class="faint">Window: {esc(measure["window"])}. '
                f'Method: {esc(measure["method_version"])}.</span></li>'
            )
        if rows:
            columns.append(
                f'<div class="pcol"><h3><span class="pill {party}">{party}</span></h3>'
                f'<ul class="pcol-list">{"".join(rows)}</ul></div>'
            )
    if not columns:
        return ""
    return (
        '<section class="participation"><h2>Participation in eligible message claims</h2>'
        '<p class="subhead">Each measure keeps one count unit from numerator through denominator.</p>'
        f'<div class="pcols">{"".join(columns)}</div>'
        # S67-1. Office participation and publication participation are stacked one line apart and
        # their denominators are different populations. A reader who assumes they should reconcile
        # concludes one of them is wrong, which is the cheapest way to lose an honest reader.
        f'<p class="muted"><small>{esc(public_strings.DENOMINATOR_BASES_NOTE)}</small></p>'
        '</section>'
    )


def details_block(summary: str, body: str, *, name: str = "") -> str:
    """Wrap a method block in a collapsed disclosure with a plain-English summary line.

    S67-1. Participation tables and classification lanes used to sit ABOVE the composites, so the
    first thing a stranger read was a denominator. They are unchanged and one click away; only their
    position in the reading order moved. Native <details>, so this costs no script and still works
    with the stylesheet stripped."""
    if not body:
        return ""
    attr = f' data-disclosure="{esc(name)}"' if name else ""
    return (f'<details class="method"{attr}><summary>{esc(summary)}</summary>'
            f'<div class="dbody">{body}</div></details>')


def front_door(depth: int = 0) -> str:
    """The one sentence a stranger needs, above everything else on the homepage.

    docs/39 H1 and §6. Three weeks public with an audience of about two, and the top of the page
    opened with a temporal-state banner. Someone arriving from a shared link has to learn what this
    is before any measurement means anything, and they will not read a methodology page to find
    out."""
    root = "../" * depth
    return (
        f'<p class="frontdoor">{esc(public_strings.FRONT_DOOR)}</p>'
        f'<p class="frontdoor-links"><a href="{root}methodology.html">How it works</a> '
        f'&middot; <a href="{root}about.html">Who makes it</a></p>'
    )


def instrument_status_header(depth: int = 0, *, beta_enabled: bool | None = None) -> str:
    """Central status header. The beta label has its own dark deployment gate."""
    root = "../" * depth
    enabled = public_strings.beta_label_enabled() if beta_enabled is None else beta_enabled
    beta = (f'<span class="pill">{esc(public_strings.BETA_LABEL)}</span> ' if enabled else "")
    return (
        '<div class="banner instrument-status">'
        f'{beta}<strong>Instrument status.</strong> '
        f'<a href="{root}status/index.html">Operating checks</a> &middot; '
        f'<a href="{root}corrections/index.html">Corrections</a> &middot; '
        f'<a href="{root}methodology.html">Method</a></div>'
    )


def class_lanes_panel(day_data: dict, depth: int = 0) -> str:
    """Render four public lanes from the ruled classification layer."""
    root = "../" * depth
    rows, _withheld = privacy.filter_rows(day_data.get("top_synchronized") or [])
    lanes = {"message": [], "nomenclature": [], "procedure": [], "raw": []}
    for row in rows:
        if row.get("offices", config.SYNC_MIN_MEMBERS) < config.SYNC_MIN_MEMBERS:
            continue      # three releases, but fewer than three offices
        phrase = row.get("ngram") or row.get("label") or ""
        classification = eligibility.classify_phrase(
            phrase, day=day_data.get("day"), family_count=row.get("family_count")
        )
        surface_class = classification["surface_class"]
        lane = ("message" if surface_class == "message" else
                "nomenclature" if surface_class == "nomenclature" else
                "procedure" if surface_class in {"procedural", "biographical"} else "raw")
        lanes[lane].append((phrase, surface_class))
    labels = (
        ("message", "Messages"),
        ("nomenclature", "Shared names"),
        ("procedure", "Procedure"),
        ("raw", "Raw observations"),
    )
    columns = []
    for lane, label in labels:
        items = "".join(
            f'<li data-surface-class="{esc(surface_class)}">{esc(phrase)}</li>'
            for phrase, surface_class in lanes[lane][:5]
        ) or '<li class="muted">No observations in this lane.</li>'
        columns.append(
            f'<div class="pcol" data-class-lane="{lane}"><h3>{label}</h3><ul>{items}</ul></div>'
        )
    return (
        '<section class="class-lanes"><h2>Classification lanes</h2>'
        '<p class="subhead">The deterministic classifier separates messages, shared names, '
        'procedure, and retained raw observations.</p>'
        f'<div class="pcols">{"".join(columns)}</div>'
        f'<p class="muted"><small>Raw observations remain available in the '
        f'<a href="{root}api/index.html">experimental exports</a>.</small></p></section>'
    )


def _calendar_lag_days(measured_day, product_day):
    """Return how many calendar days measured_day trails product_day (never negative)."""
    try:
        measured = datetime.strptime(measured_day, "%Y-%m-%d").date()
        product = datetime.strptime(product_day, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return 0
    return max(0, (product - measured).days)


def _reading_age_hours(generated_at, now=None):
    """Return the reading age in hours from an assemble manifest timestamp, or None."""
    if not generated_at:
        return None
    try:
        stamped = datetime.strptime(generated_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None
    reference = now or datetime.now(timezone.utc)
    return (reference - stamped).total_seconds() / 3600.0


def temporal_state(measured_day, product_day, *, age_hours=None, degraded=False,
                   forced_finalize=False, source_ok=True):
    """Resolve one of the five R-36.4 temporal states for a measured reading.

    measured_day is the day the homepage shows. product_day is the expected latest
    complete day (the prior calendar day). A reading is current only when it is the
    expected day, not degraded or force-finalized, and within 36 hours.
    """
    if not source_ok or not measured_day:
        return "no_current_reading"
    lag = _calendar_lag_days(measured_day, product_day) if product_day else 0
    if lag > 1:
        return "publication_delayed"
    if degraded or forced_finalize:
        return "latest_available"
    if lag == 1:
        return "latest_complete"
    if age_hours is not None and age_hours > 60:
        return "latest_available"
    if age_hours is not None and age_hours > 36:
        return "latest_complete"
    return "today"


def reading_state(measured_day, product_day, manifest, *, age_hours=None, source_ok=True) -> dict:
    """The resolved R-36.4 state of a measured reading against its assemble manifest: THE one
    resolution the homepage renders and the docs/23 section 7.3 site-current clause reads, and the
    one the owners brief's streak arm reads (S74-15 P2), so the two cannot disagree on a Monday.

    Returns {"state", "measured_day", "product_day", "lag_days", "degraded", "forced_finalize"}.
    The gate clause passes on state "today" or "latest_complete": lag at most 1 and the measured day
    neither degraded nor force-finalized. age_hours refines "today" against a stale render clock
    for the homepage; the clause as written does not read it, so the brief passes None."""
    manifest = manifest if isinstance(manifest, dict) else {}
    degraded, forced = bool(manifest.get("degraded")), bool(manifest.get("forced_finalize"))
    return {
        "state": temporal_state(measured_day, product_day, age_hours=age_hours, degraded=degraded,
                                forced_finalize=forced, source_ok=source_ok),
        "measured_day": measured_day, "product_day": product_day,
        "lag_days": _calendar_lag_days(measured_day, product_day) if measured_day else None,
        "degraded": degraded, "forced_finalize": forced,
    }


SITE_CURRENT_STATES = frozenset({"today", "latest_complete"})


def temporal_state_banner(state, day, lag_days=0):
    """Render the honest state line for the homepage under the R-36.4 ladder."""
    if state == "today":
        return (f'<div class="banner">Reading for <strong>{esc(day)}</strong>. '
                f'{esc(public_strings.LATE_POSTING_NOTE)}</div>')
    if state == "latest_complete":
        return f'<div class="banner">This is the latest complete day: <strong>{esc(day)}</strong>.</div>'
    if state == "publication_delayed":
        return f'<div class="banner">{esc(public_strings.publication_lag_note(day, max(2, lag_days)))}</div>'
    if state == "no_current_reading":
        return ('<div class="banner">No current reading is available. Source completeness is '
                'insufficient for a published day.</div>')
    return (f'<div class="banner">This is the latest available reading: <strong>{esc(day)}</strong>. '
            f'It is degraded or older than the current window.</div>')


def day_view_body(day, day_data, slugs_with_pages, depth, prev_day=None, next_day=None,
                  is_today=False, temporal_state=None, lag_days=0, exemplars=None):
    symmetry = _load_json(DERIVED / "symmetry" / f"{day}.json")
    root = "../" * depth
    parts = []

    # S67-1. The front door goes first on the homepage, ahead of the heading, the status header and
    # every banner. On a dated day page it is redundant (that reader followed a link into the
    # archive and the nav is already above them), so it is not repeated 32 times.
    if is_today:
        parts.append(front_door(depth))

    if temporal_state is not None:
        heading = public_strings.temporal_heading(temporal_state)
        title_line = heading if temporal_state == "today" else f"{heading}: {day}"
    else:
        title_line = "Today on OnScript" if is_today else f"OnScript · {day}"
    parts.append(f"<h1>{esc(title_line)}</h1>")
    parts.append(f'<p class="subhead">{esc(public_strings.day_tagline(day))}</p>')
    parts.append(instrument_status_header(depth))

    # Time is stated, never implied (R-36.4). The homepage names its measured state so a stale
    # or degraded reading is never labeled current. The freshest reading is the prior day's, on the
    # releases held when it was made; some offices post later than that, and the banner says so.
    if temporal_state is not None:
        parts.append(temporal_state_banner(temporal_state, day, lag_days))
    elif is_today:
        parts.append(
            f'<div class="banner">Reading for <strong>{esc(day)}</strong>. '
            f'{esc(public_strings.LATE_POSTING_NOTE)}</div>'
        )

    parts.append(banner_html(day_data, symmetry, depth=depth))
    parts.append(day_corrections(day, depth))

    # Two Daily Lines side by side (caucus sizes from the day's symmetry audit → denominators in view)
    caucus = {p: denominators.party_denominator(((symmetry or {}).get("parties", {}) or {}).get(p))[0]
              for p in ("D", "R")} if isinstance(symmetry, dict) else {}
    parts.append('<div class="lines">')
    parts.append(daily_line_panel("D", day_data, caucus=caucus.get("D")))
    parts.append(daily_line_panel("R", day_data, caucus=caucus.get("R")))
    parts.append("</div>")

    # Art. VIII (no silent edits): disclose that something was withheld, in AGGREGATE only. Never a
    # per-row placeholder — a row reading "1 phrase withheld, 10 members" is itself a pointer to the
    # person. The count names nobody.
    n_withheld = privacy.filter_rows(day_data.get("top_synchronized") or [])[1]
    if n_withheld:
        parts.append(
            f'<p class="muted"><small>{n_withheld} phrase famil'
            f'{"y" if n_withheld == 1 else "ies"} withheld from this day under the '
            f'<a href="{root}methodology.html">privacy floor</a> (phrases naming a private '
            f'individual). Content-neutral protection applied identically to both parties: no '
            f'threshold changed and no finding was produced.</small></p>'
        )

    # S67-2b. The flagship visual sits directly under the composites: it is the one thing on the
    # page that shows the instrument doing what it claims to do, and until now the only adoption
    # curves on the site were one click and one phrase page away.
    if is_today and exemplars:
        parts.append(adoption_exemplar_panel(exemplars, depth=depth, slugs_with_pages=slugs_with_pages))

    # S67-1. Method blocks, collapsed. Same content, same numbers, no longer ahead of the reading.
    parts.append(details_block(public_strings.DISCLOSURE_PARTICIPATION,
                               participation_panel(day_data), name="participation"))

    if is_today:
        parts.append(details_block(public_strings.DISCLOSURE_CLASS_LANES,
                                   class_lanes_panel(day_data, depth), name="class-lanes"))

    # links to audit + methodology
    audit_link = (
        f'<a href="{root}methodology.html">symmetry audit &amp; methodology</a>'
        if not symmetry
        else f'<a href="{root}methodology.html">nightly symmetry audit</a>'
    )
    parts.append(
        f'<p class="muted"><small>Nightly symmetry audit: {audit_link}. '
        f'{esc(public_strings.DAY_CITATION_SHORT_NOTE if any("claim-shortfall" in p for p in parts) else public_strings.DAY_CITATION_NOTE)}</small></p>'
    )
    # R-36.8: this table lists repeated phrase observations unfiltered by class, so it can include
    # names, procedures, and biography. The heading names that unfiltered nature and the disclaimer
    # states it, rather than implying every row is a coordinated message.
    parts.append("<h2>Repeated phrase observations</h2>")
    parts.append(
        f'<p class="subhead">{esc(public_strings.LEXICAL_TABLE_DISCLAIMER)} '
        "The sparkline is the phrase's 14-day trajectory.</p>"
    )
    # R3 / #146 — per-party columns, DARK until FEATURES["party_columns"]. Flag OFF => the current
    # pooled sync_table (byte-identical), so the redesign ships dark and the flip stays Michael's.
    if config.feature_on("party_columns"):
        parts.append(party_columns_table(day_data, slugs_with_pages, depth, caucus))
    else:
        parts.append(sync_table(day_data, slugs_with_pages, depth))
    audited = (symmetry or {}).get("parties", {}) or {}
    if any(denominators.party_denominator(audited.get(p))[1] == denominators.STATE_HORIZON
           for p in config.COMPOSITE_PARTIES):
        parts.append(f'<p class="muted"><small>{esc(public_strings.NO_PARTY_TOTALS_YET)}</small></p>')

    # 1.7a The Duet — dark until FEATURES["duet"]; returns "" both when the flag is off and on the
    # (common) days where no phrase clears the bar on both sides.
    parts.append(duet_panel(day_data, depth))

    # prev/next nav (day pages only)
    if not is_today:
        prev_html = (
            f'<a href="{root}day/{esc(prev_day)}.html">&larr; {esc(prev_day)}</a>' if prev_day else "<span></span>"
        )
        next_html = (
            f'<a href="{root}day/{esc(next_day)}.html">{esc(next_day)} &rarr;</a>' if next_day else "<span></span>"
        )
        parts.append(f'<div class="nav-pn">{prev_html}{next_html}</div>')
    else:
        # The homepage is the ENTRY POINT to the permanent day chain. Without these two links,
        # index.html referenced zero day pages and the prev/next chain had no way in — every day we
        # have ever published was reachable only by typing its URL. `prev_day` here is the previously
        # published day (the day before this "today" reading), so the archive is one click deep.
        prev_html = (
            f'<a href="{root}day/{esc(prev_day)}.html">&larr; {esc(prev_day)}</a>' if prev_day else "<span></span>"
        )
        parts.append(
            f'<div class="nav-pn">{prev_html}'
            f'<a href="{root}day/index.html">Every published day &rarr;</a></div>'
        )
        parts.append(
            f'<p class="muted" style="margin-top:26px"><a href="{root}phrases/index.html">Browse all tracked phrases &rarr;</a></p>'
        )

    return "".join(parts)


# ---------------------------------------------------------------------------
# The date archive (/day/index.html)
# ---------------------------------------------------------------------------
_MONTH_NAMES = ("January", "February", "March", "April", "May", "June",
                "July", "August", "September", "October", "November", "December")


def _month_label(day: str) -> str:
    """'2026-07-18' -> 'July 2026'. Falls back to the raw day on anything unparseable — a malformed
    day string must never crash the archive index."""
    try:
        y, m, _ = str(day).split("-")
        return f"{_MONTH_NAMES[int(m) - 1]} {y}"
    except Exception:
        return str(day)


def days_index_body(rendered) -> str:
    """The date archive: every published day, newest first, grouped by month.

    ``rendered`` is the same [(day, data)] list build_site() renders pages from (ascending), so the
    index and the pages cannot drift — every entry here has a page, and every page is listed here.
    That correspondence is the locked test in tests/test_day_nav.py.

    Days carrying no Daily Lines (the composite voice did not run, or nothing cleared the citation
    threshold) are marked as such rather than omitted: dropping them would silently rewrite the
    record of which days we published, and the whole archive is the compounding asset."""
    if not rendered:
        return ("<h1>Every published day</h1>"
                "<p class='muted'>No days have been published yet.</p>")

    newest_first = list(reversed(rendered))
    n = len(newest_first)
    parts = ["<h1>Every published day</h1>"]
    parts.append(
        f'<p class="subhead">Every day OnScript has published, newest first — {n} '
        f'day{"" if n == 1 else "s"}, from {esc(rendered[0][0])} to {esc(rendered[-1][0])}. '
        f'Each day keeps its own page with that day&rsquo;s composites, receipts, and synchronized '
        f'phrases.</p>'
    )

    current_month = None
    open_list = False
    for day, data in newest_first:
        month = _month_label(day)
        if month != current_month:
            if open_list:
                parts.append("</ul>")
            parts.append(f"<h2>{esc(month)}</h2>")
            parts.append('<ul class="daylist">')
            current_month, open_list = month, True
        note = "" if has_daily_lines(data) else ' <span class="faint">— phrases only</span>'
        parts.append(f'<li><a href="{esc(day)}.html">{esc(day)}</a>{note}</li>')
    if open_list:
        parts.append("</ul>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Phrase pages
# ---------------------------------------------------------------------------
# 1.3 origination (R2 / docs/21 §3.2), DARK until FEATURES["authors_vessels"]. The author LEADERBOARD is
# dropped (#143: it was tenure- + chamber-confounded and nomenclature-contaminated — "Chip Roy authored
# the SAVE Act" is a member typing a bill's name first, not authoring a message). What survives is
# per-phrase origination under three controls: (a) SPAN — a nomenclature phrase gets NO authorship claim;
# (b) a coordination FLOOR — below it, first-use is a chamber artifact (at peak>=2 the "authors" are all
# senators), not origination; (c) BORN-COORDINATED — multiple day-0 first-sayers means no single author.
ORIGINATION_PEAK_FLOOR = 15   # #143 confound control (its only prior home was an incidental default)


def _origination_line(pdata) -> str:
    """The SPAN-gated, floor-gated, born-coordinated origination string for a phrase's 'First recorded' row
    (1.3 / R2). Returns display HTML. Party-blind; reads only the phrase's own record + the committed
    nomenclature tables (usable even while the display tagger is dark)."""
    fs = pdata.get("first_seen") or {}
    fs_date, fs_bio, tie = fs.get("date", ""), fs.get("bioguide"), fs.get("tie") or []
    ngram, peak = pdata.get("ngram", ""), pdata.get("peak_units")
    cong = pdata.get("congress") or (util.congress_for_date(fs_date) if fs_date else None)
    if cong and ngram and nomenclature.is_nomenclature(ngram, int(cong)):
        return (f'{esc(fs_date)} <span class="faint">(first recorded — an official name, '
                f'not an authored phrase)</span>')
    if not earlier_use.may_name_first_office(ngram):
        return f'{esc(fs_date)} <span class="faint">(first day since January 2025; no first office is named)</span>'
    if not isinstance(peak, int) or peak < ORIGINATION_PEAK_FLOOR:
        return (f'{esc(fs_date)} <span class="faint">(first recorded — below the '
                f'{ORIGINATION_PEAK_FLOOR}-member coordination floor, so first use is not origination)</span>')
    if tie:
        names = ", ".join(member_name(b) for b in (([fs_bio] + list(tie)) if fs_bio else list(tie)))
        return (f'{esc(fs_date)} — <strong>born coordinated</strong> '
                f'<span class="faint">(no single author; first said together by {names})</span>')
    return f"{esc(fs_date)} by {member_name(fs_bio)}"


def phrase_evidence_body(pdata: dict, evidence: dict | None = None) -> str:
    """Render a bounded, metadata-only peak-day receipt set, or nothing below quorum."""
    ngram, slug = pdata.get("ngram") or "", pdata.get("slug") or ""
    # Art. XIII is intentionally repeated at render even though the builder checks before write.
    if not ngram or privacy.is_suppressed(ngram):
        return ""
    source = PHRASE_EVIDENCE if evidence is None else evidence
    records = source.get("phrases", {}) if isinstance(source, dict) else {}
    record = own_text_evidence(records.get(slug)) if isinstance(records, dict) else None
    if not isinstance(record, dict) or int(record.get("grounded_units") or 0) < 3:
        return ""

    safe = []
    for receipt in record.get("receipts") or []:
        if not isinstance(receipt, dict):
            continue
        url = _safe_http_url(receipt.get("url"))
        withheld = receipt.get("link_withheld") is True
        values = [receipt.get(k) for k in ("member", "party", "state", "date", "url")]
        if not (url or withheld) or privacy.is_suppressed(" ".join(str(v or "") for v in values)):
            continue
        safe.append({**receipt, "url": "" if withheld else url})
    # Three offices, not three releases of one office (phrase_evidence.QUORUM reads both).
    if len({(r.get("member"), r.get("state")) for r in safe}) < 3:
        return ""

    # At most three per side: bounded and symmetric even when one party supplied most of the units.
    visible = []
    for party in config.COMPOSITE_PARTIES:
        visible.extend([r for r in safe if r.get("party") == party][:3])
    if len(visible) < 3:
        visible = safe[:6]
    total = int(record.get("grounded_units") or 0)
    day = record.get("peak_day") or ""

    symmetry = _load_json(DERIVED / "symmetry" / f"{day}.json") if day else None
    parties = symmetry.get("parties", {}) if isinstance(symmetry, dict) else {}
    count_bits = []
    for party in config.COMPOSITE_PARTIES:
        count = int((record.get("counts") or {}).get(party) or 0)
        if not count:
            continue
        denom = (denominators.party_denominator(parties.get(party))[0]
                 if isinstance(parties, dict) else None)
        shared = denominators.office_share(count, denom)
        count_bits.append(f"{esc(party)}: {esc(count)} of {esc(shared['eligible'])}"
                          if shared["denominator_state"] == denominators.STATE_OK
                          else f"{esc(party)}: {esc(count)}")
    denominator_line = f' <span class="faint">({"; ".join(count_bits)})</span>' if count_bits else ""

    rows = []
    for receipt in visible:
        party, state = receipt.get("party"), receipt.get("state")
        if receipt["url"]:
            archived = _wayback_url(receipt["url"], receipt.get("date"))
            links = (f'<a href="{esc(receipt["url"])}" rel="nofollow noopener">source</a> '
                     f'&middot; <a href="{esc(archived)}" rel="nofollow noopener">{public_strings.WAYBACK_LINK_LABEL}</a>')
        else:
            links = '<span class="faint">link withheld for privacy</span>'
        rows.append(
            '<div class="receipt"><div class="rhead">'
            f'{cited_member_name(receipt)} ({esc(party)}-{esc(state)}) &middot; {esc(receipt.get("date"))} '
            f'&middot; {links}</div></div>'
        )
    withheld_n = int(record.get("links_withheld") or 0)
    withheld_line = ("" if not withheld_n else
                     f' {esc(withheld_n)} of the {esc(total)} {"is" if withheld_n == 1 else "are"} counted '
                     f'here without a link, because the release names a private person.')
    return (
        '<h2>Peak-day evidence</h2>'
        f'<p class="subhead">On {esc(day)}, this exact phrase is grounded in {esc(total)} distinct '
        f'source unit{"" if total == 1 else "s"} (an office or joint-release family). '
        + ('' if evidence_over_peak(slug, public_phrase_window(pdata)["peak_units"], source) else
           'The Peak figure above is the largest count for either party; this evidence total counts '
           'grounded units across both parties on that same day. ')
        + 'Showing '
        f'{esc(len(visible))} of {esc(total)} source receipts.{withheld_line}{denominator_line}</p>'
        + "".join(rows)
    )


def earlier_use_text(ngram: str) -> str:
    """The phrase page's answer to "was this said before 2025?", in one of three wordings."""
    found = earlier_use.lookup(ngram)
    if found["state"] == earlier_use.HELD:
        return (f'{esc(earlier_use.held_sentence(found))} '
                f'<span class="faint">{esc(public_strings.EARLIER_USE_THIN_NOTE)}</span>')
    if found["state"] == earlier_use.NONE:
        return (f'{esc(public_strings.EARLIER_USE_NONE)} '
                f'<span class="faint">{esc(public_strings.EARLIER_USE_THIN_NOTE)}</span>')
    return esc(public_strings.EARLIER_USE_UNCHECKED)


def phrase_page_body(pdata, depth=1, evidence=None):
    ngram = pdata.get("ngram", "")
    fs = pdata.get("first_seen") or {}
    source_fs_date = fs.get("date", "")
    window = public_phrase_window(pdata)
    fs_date = window["first_day"]
    peak = window["peak_units"]
    peak_day = window["peak_day"]
    dfw = pdata.get("df_weight")
    series = window["series"]

    parts = [f'<h1>&ldquo;{esc(ngram)}&rdquo;</h1>']
    # S67-6. The heading is the NORMALIZED key, which is the phrase's identity and stays. Underneath
    # it, one real spelling from the sources, so "1 8 billion" reads as measurement output rather
    # than as a broken string. Display only: nothing downstream reads this, and a phrase with no
    # surface on record simply does not get the line.
    surface = str(PHRASE_SURFACES.get(pdata.get("slug") or "") or "")
    if surface and not privacy.is_suppressed(surface):
        parts.append(
            f'<p class="surface"><span class="slabel">{esc(public_strings.SURFACE_FORM_LABEL)}</span>'
            f'&ldquo;{esc(surface)}&rdquo;</p>'
            f'<p class="normkey">{esc(public_strings.SURFACE_FORM_NOTE)} '
            f'Normalized key: {esc(ngram)}</p>'
        )
    # docs/19 §2b — nomenclature tag on the phrase/curve page (DARK until FEATURES["nomenclature_tags"]).
    # Congress from the row if present, else the first-seen date; skip silently if neither resolves.
    if config.feature_on("nomenclature_tags") and ngram:
        _cong = pdata.get("congress") or (util.congress_for_date(fs_date) if fs_date else None)
        _v = nomenclature.is_nomenclature(ngram, int(_cong)) if _cong else None
        if _v:
            parts.append(f'<p class="nomnote">{_nomenclature_chip(_v).strip()}</p>')
    parts.append('<p class="subhead">Adoption curve: how many independent sources in each party used this exact phrase, by day. A source is one office, or one joint release or shared letter however many offices issued it. '
                 'Where at least three distinct offices can be grounded, peak-day source receipts appear below.</p>')
    if pdata.get("no_longer_tracked"):
        parts.append(f'<div class="banner">{esc(public_strings.NO_LONGER_TRACKED_NOTE)}</div>')

    parts.append('<div class="chartbox scroll">')
    over = evidence_over_peak(pdata.get("slug") or "", peak, evidence)
    parts.append(curve_svg(series, peak_label=not over))
    parts.append(_series_legend())
    parts.append("</div>")
    if over:
        parts.append('<p class="muted"><small>This curve is drawn from a daily record that undercounts at '
                     'least one day. See the Peak line.</small></p>')

    source_first_is_public = bool(source_fs_date and source_fs_date >= config.STAGE1_EPOCH)

    parts.append('<dl class="kv">')
    # 1.3 origination (R2), DARK until FEATURES["authors_vessels"]: SPAN-gated + coordination-floored +
    # born-coordinated. Flag OFF => the current unchanged line (byte-identical), so the redesign ships
    # dark and the release flip stays Michael's (docs/21 §3.2).
    if not series:
        parts.append(
            f'<dt>Public-window record</dt><dd>No observations in the public window beginning '
            f'{esc(config.STAGE1_EPOCH)}.</dd>'
        )
    elif not source_first_is_public:
        parts.append(
            f'<dt>First recorded in the public window</dt><dd>{esc(fs_date)} '
            '<span class="faint">(first active day in the public window; this derived record does not '
            'identify that day&rsquo;s first carrier)</span></dd>'
        )
    elif "lane" not in fs and "corpus_start" not in fs:
        # A record this old does not state which statements its first date was measured against. Of the
        # 276 such pages live on 2026-12-22, 100 printed a first use later than one in the corpus, so
        # the date is given for what it is and nobody is named as first.
        parts.append(
            f'<dt>Earliest day in this page&rsquo;s record</dt><dd>{esc(fs_date)} <span class="faint">(this '
            'record does not state where its search of the corpus began, so an earlier use is not ruled '
            'out and no first office is named)</span></dd>'
        )
    elif config.feature_on("authors_vessels"):      # _origination_line asks earlier_use before naming anyone
        parts.append(f"<dt>First recorded in our corpus</dt><dd>{_origination_line(pdata)}</dd>")
    elif not earlier_use.may_name_first_office(ngram):
        # An older release carries it, or nobody has looked: the date is a date, and no office is named.
        parts.append(f'<dt>{public_strings.FIRST_DAY_LABEL}</dt><dd>{esc(fs_date)}</dd>')
    else:
        observed = surges.first_observed(pdata, default_corpus_start=config.STAGE1_EPOCH)
        observed_ties = observed.get("ties") or []
        if observed.get("originator_bioguide"):
            who = f"; first observed office: {member_name(observed['originator_bioguide'])}"
        elif observed_ties:
            who = "; tied observations: " + ", ".join(member_name(value) for value in observed_ties)
        else:
            who = ""
        parts.append(
            f'<dt>First observed in our corpus</dt><dd>{esc(fs_date)}; Lane {esc(observed["lane"])}; '
            f'corpus begins {esc(observed["corpus_start"])}; precision: {esc(observed["precision"])}'
            f'{who}</dd>'
        )
    parts.append(f"<dt>Before 2025</dt><dd>{earlier_use_text(ngram)}</dd>")
    if over:
        parts.append(
            f'<dt>Peak</dt><dd>At least {esc(over["count"])} {esc(distill._PARTY_FULL[over["party"]])} source units on '
            f'{esc(over["day"])}, counted from the source receipts. <span class="faint">This page&rsquo;s '
            f'daily record holds no more than {esc(peak)} for any day, so it undercounts and its own peak '
            'is not given.</span></dd>'
        )
    elif peak is not None:
        peak_data = _load_json(DERIVED / "days" / f"{peak_day}.json") if peak_day else None
        peak_has_page = isinstance(peak_data, dict) and (
            has_daily_lines(peak_data) or bool(peak_data.get("top_synchronized")))
        peak_date = (f'<a href="{"../" * depth}day/{esc(peak_day)}.html">{esc(peak_day)}</a>'
                     if peak_has_page else esc(peak_day))
        parts.append(f'<dt>Peak</dt><dd>{esc(peak)} independent sources in one day'
                     f'<span class="faint"> &middot; {peak_date}</span></dd>')
    if dfw is not None:
        parts.append('<dt>Distinctiveness</dt><dd><span class="faint">The full-history weight is withheld '
                     'until the Archive release; it is not part of these public-window statistics.</span></dd>')
    parts.append(f"<dt>Data points</dt><dd>{len([r for r in series if isinstance(r, dict)])} active days</dd>")
    parts.append("</dl>")

    parts.append(phrase_evidence_body(pdata, evidence=evidence))

    parts.append(
        f'<p class="muted"><small>Public Stage-1 phrase statistics begin {esc(config.STAGE1_EPOCH)}; the '
        'corpus holds a few statements dated before that. Statement counts by year are on the '
        f'<a href="../methodology.html">Methodology</a> page. Our older releases, back to 2001, are used '
        "on this page only to say whether the phrase was in use before 2025.</small></p>"
    )
    parts.append('<p style="margin-top:22px"><a href="../phrases/index.html">&larr; All phrases</a></p>')
    return "".join(parts)


def phrases_index_body(top):
    parts = ["<h1>Tracked phrases</h1>"]
    parts.append(
        '<p class="subhead">Adoption curves across members, counted since January 2025. Many of these phrases '
        'are older than that, and each phrase page says whether we hold an earlier use. '
        "When a phrase jumps from a handful of members to dozens in a day, the convergence is the measurement — "
        "we record who said what, and when, and let you draw your own conclusions about why.</p>"
    )

    def render_table(rows, heading, sort_label):
        rows = [r for r in (rows or []) if isinstance(r, dict)]
        if not rows:
            return ""
        out = [f"<h2>{esc(heading)}</h2>"]
        out.append(f'<p class="subhead">{esc(sort_label)}</p>')
        head = (
            "<tr><th>Phrase</th><th>Party</th><th class='num'>Peak</th>"
            f"<th class='num'>Velocity</th><th>{public_strings.FIRST_DAY_LABEL}</th></tr>"
        )
        body = []
        for r in rows[:40]:
            slug = r.get("slug", "")
            ngram = r.get("ngram", "")
            party = r.get("party", "")
            fs = r.get("first_seen") or {}
            vel = r.get("velocity")
            vel_txt = f"{vel:.1f}" if isinstance(vel, (int, float)) else esc(vel)
            cell = (
                f'<a href="{esc(slug)}.html">{esc(ngram)}</a>'
                if slug in SLUGS_WITH_PAGES
                else esc(ngram)
            )
            body.append(
                f"<tr><td>{cell}</td>"
                f'<td><span class="pill {esc(party)}">{esc(party)}</span></td>'
                f'<td class="num">{esc(r.get("offices", r.get("day_peak")))}</td>'
                f'<td class="num">{esc(vel_txt)}</td>'
                f'<td class="muted"><small>{esc(fs.get("date",""))}</small></td></tr>'
            )
        out.append(
            '<div class="scroll"><table>'
            f"<thead>{head}</thead><tbody>{''.join(body)}</tbody></table></div>"
        )
        return "".join(out)

    # Art. XIII: the one display path that does NOT route through build.collapse_and_rank (the peak
    # table below does), so it needs its own filter.
    parts.append(render_table(privacy.filter_rows(top.get("by_velocity") or [])[0], "Fastest-spreading", "Ranked by adoption velocity — phrases going viral within a caucus."))
    # S67-6. The Velocity column has been a ranked number with no definition anywhere on the site.
    # The sentence is the owning docstring's calculation (pipeline/build._velocity) in reader words.
    parts.append(f'<p class="muted"><small>{esc(public_strings.VELOCITY_DEFINITION)}</small></p>')
    # collapse near-dups on the peak table (render-time refresh); the velocity table keeps its own order.
    parts.append(render_table(
        build.collapse_and_rank(top.get("by_peak") or [], k=40),
        "Repeated phrase observations",
        public_strings.LEXICAL_TABLE_DISCLAIMER + " Ranked by peak single-day member count."))
    parts.append(
        f'<p class="muted"><small>{esc(public_strings.PARTY_IMBALANCE_NOTE)} '
        f'See the <a href="../methodology.html">nightly symmetry audit</a>.</small></p>')
    return "".join(parts)


# ---------------------------------------------------------------------------
# Methodology page (the neutrality armor)
# ---------------------------------------------------------------------------
def symmetry_table(sym):
    if not isinstance(sym, dict):
        return '<p class="muted">No symmetry audit is available yet.</p>'
    parties = sym.get("parties") or {}
    head = (
        "<tr><th>Metric</th><th class='num'>Democrats</th><th class='num'>Republicans</th></tr>"
    )
    d = parties.get("D") or {}
    r = parties.get("R") or {}

    def row(label, key, fmt=None):
        dv = d.get(key)
        rv = r.get(key)
        if fmt == "pct":
            dv, rv = _pct(dv), _pct(rv)
        else:
            dv, rv = esc(dv if dv is not None else "—"), esc(rv if rv is not None else "—")
        return f"<tr><td>{esc(label)}</td><td class='num'>{dv}</td><td class='num'>{rv}</td></tr>"

    # Every row is scoped to the audited day (labeled so no one reads a cumulative corpus total as
    # "ingested today"); caucus size is the full corpus caucus proxy, so Coverage = the share of the
    # caucus that spoke that day. §Session-5.
    rows = [
        row("Statements ingested (this day)", "statements_ingested"),
        row("Observed publishing offices (this day)", "observed_publishing_offices"),
        row("Eligible caucus offices (date-effective)", "date_effective_eligible_caucus_offices"),
        row("Source-supported offices (explicitly attested)", "source_supported_offices"),
        row("Publications (this day)", "publications"),
        row("Document families (this day)", "document_families"),
        row("Source collection health", "source_collection_health"),
        row("Legacy coverage estimate (deprecated)", "coverage_pct", "pct"),
        row("Tokens in (this day)", "tokens_in"),
        row("Tokens out (this day)", "tokens_out"),
        row("Claims published (this day)", "claims_published"),
        row("Claims dropped (this day)", "claims_dropped"),
    ]
    table = (
        '<div class="scroll"><table>'
        f"<thead>{head}</thead><tbody>{''.join(rows)}</tbody></table></div>"
    )
    detail = sym.get("source_collection_health_detail") or public_strings.SOURCE_HEALTH_LIMIT
    deprecated = ((sym.get("deprecated_fields") or {}).get("parties.*.coverage_pct")
                  or public_strings.COVERAGE_DEPRECATION_NOTE)
    refused = ""
    if any(denominators.party_denominator(parties.get(p))[1] == denominators.STATE_HORIZON
           for p in ("D", "R")):
        refused = f'<p class="muted"><small>{esc(public_strings.ROSTER_HORIZON_NOTE)}</small></p>'
    return table + refused + f'<p class="muted"><small>{esc(detail)} {esc(deprecated)}</small></p>'


def _group(party: str) -> str:
    return {"D": "Democratic", "R": "Republican", "I": "Independent"}[party]


def _about(n: int) -> str:
    """A count made by matching addresses and headlines, so its last digits are not exact: two figures of it."""
    if n < 100:
        return str(n)
    unit = 10 ** (len(str(n)) - 2)
    return f"about {int(n / unit + 0.5) * unit:,}"


def text_gaps_html(gaps) -> str:
    """Releases held as an address with no text, by party, from office_gaps.without_text."""
    if not isinstance(gaps, dict) or not any((row or {}).get("releases") for row in gaps.values()):
        return f"<p>{esc(public_strings.TEXT_GAPS_GENERAL)}</p>"
    share, parts = {}, []
    for party in config.ALL_PARTIES:
        row = gaps.get(party) or {}
        n, total = int(row.get("without_text") or 0), int(row.get("releases") or 0)
        share[party] = n / total if total else 0.0
        parts.append(f"{_about(n)} of {_about(total)} {_group(party)} releases ({share[party]:.1%})")
    d, r = (round(share[p], 3) for p in config.COMPOSITE_PARTIES)
    larger = ("The share is the same for both parties." if d == r else
              f"The gap is larger for {_group('D' if d > r else 'R')} releases.")
    return (f"<p><strong>Releases with no text.</strong> For some releases our source gave us an address and no "
            f"text, and we found no other copy: {parts[0]}, {parts[1]} and {parts[2]}. {larger} "
            f"{esc(public_strings.TEXT_GAPS_EFFECT)}</p>")


def shared_text_html(shared) -> str:
    """Releases that share one stored text under several headlines, by party, from office_gaps.shared_text."""
    if not isinstance(shared, dict) or not any((row or {}).get("releases") for row in shared.values()):
        return f"<p>{esc(public_strings.SHARED_TEXT_GENERAL)} {esc(public_strings.SHARED_TEXT_EFFECT)}</p>"
    parts = [f"{int((shared.get(p) or {}).get('same_text') or 0):,} of {int((shared.get(p) or {}).get('releases') or 0):,} "
             f"{_group(p)} releases" for p in config.ALL_PARTIES]
    return (f"<p><strong>Releases with another text.</strong> {parts[0]}, {parts[1]} and {parts[2]} have the same text as "
            f"releases from the same office under at least two other headlines, so nearly all hold a website box, an office "
            f"address or another item&rsquo;s text in place of their own. "
            f"{esc(public_strings.SHARED_TEXT_EFFECT)}</p>")


def second_copies_html(copies) -> str:
    """Releases counted twice, by party, from office_gaps.second_copies. A minimum, so it is rounded down."""
    if not isinstance(copies, dict) or not any(copies.values()):
        return f"<p>{esc(public_strings.SECOND_COPIES_GENERAL)}</p>"
    low = {p: n if n < 100 else n - n % 10 ** (len(str(n)) - 2) for p, n in copies.items()}
    parts = [f"{low.get(p) or 0:,} {_group(p)} releases" for p in config.ALL_PARTIES]
    return (f"<p><strong>Releases counted twice.</strong> {esc(public_strings.SECOND_COPIES_GENERAL)} We find at least "
            f"{parts[0]}, {parts[1]} and {parts[2]} that repeat another with the same site, date and headline.</p>")


def office_gaps_html(record) -> str:
    """Offices with no release credited to them, releases with no text, and leadership sites, from
    office_gaps.build. Without the record the page still says each gap exists, with no number."""
    parties = record.get("parties") if isinstance(record, dict) else None
    if not isinstance(parties, dict) or not record.get("through"):
        return "".join(f"<p>{esc(text)}</p>" for text in (
            public_strings.OFFICE_GAPS_GENERAL, public_strings.TEXT_GAPS_GENERAL,
            f"{public_strings.SHARED_TEXT_GENERAL} {public_strings.SHARED_TEXT_EFFECT}", public_strings.SECOND_COPIES_GENERAL,
            public_strings.LEADERSHIP_GAPS_GENERAL))
    counts, lists = [], []
    for party in config.ALL_PARTIES:
        row = parties.get(party) or {}
        missing = row.get("none_held") or []
        counts.append(f"{len(missing)} of {row.get('offices', 0)} {_group(party)} offices")
        if missing:
            names = ", ".join(esc(m.get("name") or "name unavailable") for m in missing)
            lists.append(f"<strong>{_group(party)}:</strong> {names}.")
    out = (f"<p><strong>Offices with no release here.</strong> We hold no release credited to {counts[0]}, {counts[1]} "
           f"and {counts[2]} that had a member for at least one day from {esc(record.get('since'))} to "
           f"{esc(record['through'])}. {esc(public_strings.OFFICE_GAPS_EFFECT)} {' '.join(lists)}</p>")
    out += text_gaps_html(record.get("text_gaps")) + shared_text_html(record.get("shared_text"))
    out += second_copies_html(record.get("second_copies"))
    sites = record.get("leadership_sites") or []
    if not sites:
        return out + f"<p>{esc(public_strings.LEADERSHIP_GAPS_GENERAL)}</p>"
    n = sum(int(s.get("releases") or 0) for s in sites)
    bare = sum(int(s.get("without_text") or 0) for s in sites)
    names = ", ".join(f"{esc(s.get('label'))} ({_about(int(s.get('releases') or 0) + int(s.get('without_text') or 0))})" for s in sites)
    text = [s["first"] for s in sites if s.get("first")]
    addresses = [s["first_address"] for s in sites if s.get("without_text") and s.get("first_address")]
    held = f"{n:,} with text" + (f", the earliest dated {esc(min(text))}" if text else "")
    if bare:
        held += f", and {_about(bare)} as an address with no text" + (
            f", the earliest dated {esc(min(addresses))}" if addresses else "")
    return out + (f"<p><strong>Leadership sites.</strong> We also hold releases from sites run for a leadership post: "
                  f"{names}. That is {held}. {esc(public_strings.LEADERSHIP_GAPS_EFFECT)}</p>")


def methodology_body():
    sym = _load_json(DERIVED / "symmetry" / "latest.json")
    coverage = _load_json(DERIVED / "coverage.json") or {}

    parts = ["<h1>Methodology</h1>"]
    parts.append(f'<p class="subhead">{esc(public_strings.SYMMETRY_PROMISE)}</p>')
    parts.append('<p class="subhead">Daily readings are also available in the <a href="feed.xml">Atom feed</a>.</p>')

    # (a) two-lane model
    parts.append("<h2>The two-lane model</h2>")
    parts.append(
        "<p><strong>Lane 1 — press releases.</strong> Official member press releases (mirrored from an open "
        "corpus) are the only source that exists symmetrically for both parties. <em>Every cross-party number "
        "on this site comes from Lane 1 and Lane 1 only.</em></p>"
    )
    parts.append(
        "<p><strong>Lane 2 — Bluesky &amp; floor speech.</strong> These enrich individual context but are "
        "<em>machine-blocked from every comparative metric</em>. Lane assignment is by source, never by content, "
        "and is enforced in code — so a claim can never silently mix an asymmetric source into a party-vs-party number.</p>"
    )
    # docs/39 M2: the paragraph above describes Lane 2 in the present tense. Say plainly that it is
    # empty in production, which is the good outcome for symmetry.
    parts.append(f"<p><strong>{public_strings.LANE_TWO_POPULATION_NOTE}</strong></p>")
    parts.append(
        f"<p><strong>Public phrase window.</strong> Stage-1 phrase statistics begin "
        f"<strong>{esc(config.STAGE1_EPOCH)}</strong>. Earlier retained observations remain out of the public "
        "phrase views until the Archive and its lane disclosures are released, with one exception, next.</p>"
    )
    parts.append(f"<p><strong>First use.</strong> {esc(public_strings.FIRST_USE_METHOD_NOTE)}</p>")

    # (a2) what we measure — three standing positions, inscribed before the findings arrive
    parts.append("<h2>What OnScript measures</h2>")
    parts.append(f'<p>{esc(public_strings.PRODUCT_PROMISE)} {esc(public_strings.OBSERVATION_SCOPE)}</p>')
    parts.append("<h3>Term ladder</h3><dl class='kv'>")
    for label, meaning in public_strings.TERM_LADDER:
        parts.append(f"<dt>{esc(label)}</dt><dd>{esc(meaning)}</dd>")
    parts.append("</dl>")
    parts.append(
        "<p><strong>Verbatim coordination, not paraphrase.</strong> OnScript measures exact shared wording — the "
        "same phrase appearing in multiple members' published statements. This is what makes every count checkable: "
        "you can read the releases and see the words. It also means a <em>decline</em> in verbatim overlap once the "
        "instrument is watching is itself a finding, not a failure — when members stop reaching for identical "
        "language, we record that too. Any future instrument that tried to measure paraphrased or semantic "
        "coordination would be a separate tool with a weaker guarantee, and it would be labeled as such. It would "
        "never be folded silently into these numbers.</p>"
    )
    parts.append(
        "<p><strong>Document-family unit.</strong> One family is one support unit. Near-identical "
        "publications inside the 36-hour candidate window do not become independent support merely "
        "because several offices published the shared document. "
        + esc(public_strings.SHARED_LETTER_NOTE.format(share=config.SHARED_LETTER_SHARE_MIN,
                                                       words=config.SHARED_LETTER_SHINGLE_K))
        + "</p>"
    )
    parts.append(f"<p><strong>Stock phrases.</strong> {esc(public_strings.STOCK_PHRASE_NOTE)}</p>")
    parts.append(
        "<p><strong>No number on this site is produced by a language model.</strong> Every count, first-appearance "
        "date, adoption curve, and coverage figure is computed by deterministic code directly from the raw text. The "
        "language model does exactly one thing: render the day's already-measured phrases into readable prose. It "
        "cannot introduce a topic, a claim, or a figure the engine did not measure — a deterministic verifier blocks "
        "any line whose quotes aren't verbatim or whose numbers aren't code-computed, dropping it to a plain "
        "fallback rather than publishing it. The measurement path stays model-free through every model change.</p>"
    )
    parts.append(
        "<p><strong>Method changes are versioned.</strong> When a threshold or a rule changes, it is a dated, "
        "public, diffable change (prompts and thresholds are hashed on this page). Because the pipeline is "
        "deterministic, a method change can be re-run against the <em>entire</em> corpus, and the commitment is to "
        "publish both the old and new series side by side when one is made — so a change is a versioned, public "
        "event, never a silent re-score. Method changes since launch are dated in the session record and the "
        "corrections log; when one changes a published series, the diff and both series appear here.</p>"
    )
    # R-74.32 (S74-20): the verifier drop rate's definition changed on 2026-11-30.
    parts.append(
        f"<p><strong>Verifier drop rate.</strong> {esc(public_strings.VERIFIER_DROP_DEFINITION_NOTE)} "
        "The current and previous numbers for each window are on the status page.</p>"
    )

    # (b) nightly symmetry audit
    parts.append("<h2>Nightly symmetry audit</h2>")
    if isinstance(sym, dict):
        statement = sym.get("statement", "")
        day = sym.get("day", "")
        if statement:
            parts.append(f'<p style="font-size:16px"><em>{esc(statement)}</em></p>')
        if day:
            parts.append(f'<p class="promptmeta">Audit for {esc(day)}.</p>')
        parts.append(symmetry_table(sym))
        # identical shas for both parties
        psha = sym.get("prompts_sha") or {}
        tsha = sym.get("thresholds_sha")
        parts.append(
            '<p class="muted" style="margin-top:12px"><small>The following hashes are computed once and applied '
            "identically to both parties. If they ever differ between parties, the instrument is broken.</small></p>"
        )
        parts.append('<dl class="kv">')
        for k in ("P1", "P2", "P3"):
            if psha.get(k):
                unused = k == "P1" and not extract.MODEL_EXTRACTION_IN_USE
                parts.append(f'<dt>{esc(k)} prompt sha{" (not in use)" if unused else ""}</dt><dd class="sha">{esc(psha.get(k))}</dd>')
        if tsha:
            parts.append(f'<dt>thresholds sha</dt><dd class="sha">{esc(tsha)}</dd>')
        parts.append(f'<dt>Lane-1 only</dt><dd>{esc(sym.get("lane1_only"))}</dd>')
        parts.append(f'<dt>Degraded</dt><dd>{esc(sym.get("degraded"))}</dd>')
        parts.append("</dl>")
        # Model-voice spend, made public (radical-transparency + a live budget monitor). The composite
        # voice is a Sonnet call bounded by a $9 code ceiling and the $10 Console cap. A deterministic line
        # is not proof of $0: a rejected model text was still billed (34 such days to 2026-12-20).
        _month = str(sym.get("day", ""))[:7]
        _cost = _load_json(DERIVED / "cost" / f"{_month}.json") if _month else None
        if isinstance(_cost, dict) and _cost.get("total_usd") is not None:
            parts.append(
                f'<p class="muted" style="margin-top:12px"><small>Model-voice spend this month '
                f'({esc(_month)}): <strong>${esc(format(float(_cost["total_usd"]), ".4f"))}</strong> — '
                f'the composite is a Sonnet call bounded by a $9 code ceiling and a $10 hard cap. '
                f'{esc(public_strings.VOICE_COST_NOTE)}</small></p>'
            )
    else:
        parts.append('<p class="muted">No symmetry audit is available yet.</p>')

    # per-year coverage
    if coverage:
        parts.append("<h3>Corpus coverage by year</h3>")
        parts.append(
            f'<p class="subhead">Every Lane-1 statement held, by year of publication. The counts cover whole '
            f'years, so they include the few statements dated before the public phrase window begins on '
            f'{esc(config.STAGE1_EPOCH)}. Cross-era claims remain gated on coverage.</p>'
        )
        years = sorted(y for y in coverage.keys() if str(y) >= config.STAGE1_EPOCH[:4])
        head = "<tr><th>Year</th><th class='num'>Democrats</th><th class='num'>Republicans</th><th class='num'>Independents</th></tr>"
        body = []
        for y in years:
            c = coverage.get(y) or {}
            body.append(
                f"<tr><td>{esc(y)}</td>"
                f'<td class="num">{esc(c.get("D", 0))}</td>'
                f'<td class="num">{esc(c.get("R", 0))}</td>'
                f'<td class="num">{esc(c.get("I", 0))}</td></tr>'
            )
        parts.append('<div class="scroll"><table>' + f"<thead>{head}</thead><tbody>{''.join(body)}</tbody></table></div>")

    parts.append("<h2>What the counts leave out</h2>")
    parts.append(office_gaps_html(_load_json(DERIVED / "office-gaps.json")))
    parts.append(f"<p><strong>Text after the end mark.</strong> {esc(public_strings.END_MARK_NOTE)}</p>")

    parts.append("<h2>Capitalized phrases</h2>")
    parts.append(f"<p>{esc(public_strings.CAPITALISED_USES_NOTE)}</p>")
    parts.append(f"<p>{esc(public_strings.NAMED_THAT_DAY_NOTE)}</p>")

    # (c) live prompt text, verbatim
    parts.append("<h2>Prompt text</h2>")
    p1_in_use = extract.MODEL_EXTRACTION_IN_USE
    parts.append(
        f"<p>{esc(public_strings.PROMPTS_IN_USE_NOTE)} "
        f"{esc(public_strings.P1_IN_USE_NOTE if p1_in_use else public_strings.P1_NOT_IN_USE_NOTE)} "
        "The distiller can only "
        "build from code-computed talking-point clusters and code-computed numbers; it cannot introduce a topic, "
        "claim, or number that the deterministic engine did not measure.</p>"
    )
    # Drive the displayed files from the SAME registry that computes the published prompts_sha
    # (llm._PROMPT_FILES) so the text shown here always matches the hash on this page — an auditor who
    # re-hashes the displayed prompt gets the published value. Never hardcode versions here. §S7 (#8).
    from pipeline import llm as _llm
    prompt_files = [
        ("P1: fragment extraction" + ("" if p1_in_use else " (not in use)"), _llm._PROMPT_FILES["P1"]),
        ("P2 — Daily Line", _llm._PROMPT_FILES["P2"]),
        ("P3 — quiet day", _llm._PROMPT_FILES["P3"]),
    ]
    for label, fname in prompt_files:
        text = _read_text(PROMPTS_DIR / fname)
        parts.append(f"<h3>{esc(label)}</h3>")
        parts.append(f'<p class="promptmeta mono">{esc(fname)}</p>')
        if text:
            parts.append(f"<pre class='prompt'>{esc(text)}</pre>")
        else:
            parts.append('<p class="muted">Prompt file not found.</p>')

    # (d) taxonomy
    parts.append("<h2>Topic taxonomy (v1)</h2>")
    topics = TAXONOMY.get("topics", [])
    if topics:
        note = TAXONOMY.get("note")
        if note:
            parts.append(f'<p class="subhead">{esc(note)}</p>')
        parts.append("<ul class='tight'>")
        for t in topics:
            parts.append(f"<li><span class='mono'>{esc(t.get('id'))}</span> — {esc(t.get('label'))}</li>")
        parts.append("</ul>")
    else:
        parts.append('<p class="muted">Taxonomy not found.</p>')

    # (d2) the privacy floor (Art. XIII) — the rule, the count, the dates, the guarantees. Never a name.
    pmeta = privacy.meta()
    n_persons = pmeta.get("persons") or 0
    n_forms = sum(int((e or {}).get("forms") or 0) for e in (pmeta.get("entries") or []))
    added = ", ".join(sorted({str((e or {}).get("added")) for e in (pmeta.get("entries") or []) if e.get("added")}))
    parts.append("<h2>The privacy floor</h2>")
    parts.append(
        "<p>OnScript measures what elected officials say in public. It never publishes a private individual as a "
        "data point &mdash; regardless of how interesting. When a phrase our engine tracks contains the name of a "
        "private individual, that phrase family is withheld from every published surface: the tables, the phrase "
        "pages, the receipts, the composites, and the accounts.</p>"
    )
    parts.append(
        "<p>That includes the published data releases. The raw mirror and the phrase ledger are built from "
        "statements that sometimes name a private individual, so the same rule runs over the release assets "
        "every time they are rebuilt: each occurrence is <strong>replaced in place with a label</strong>, not "
        "deleted, so the record still shows that a name was there and how the phrase behaved. Nothing else in "
        "the payload is altered &mdash; an untouched record keeps its original bytes.</p>"
    )
    parts.append(
        f"<p>The suppression list holds <strong>{esc(n_persons)} people / {esc(n_forms)} name forms</strong>"
        f"{f' (added {esc(added)})' if added else ''}. It is applied identically to both parties, it changes no "
        "threshold and produces no finding, and it is checked on load against the full member roster and against a "
        "public list of legitimate phrases &mdash; so it provably cannot silence an elected official or an "
        "official&rsquo;s own words. The list itself is published in one-way keyed form: you can audit its size, its "
        "dates, its code, and its guarantees, but it does not disclose the names. That one omission is for the same "
        "reason as the suppression &mdash; publishing a curated list of private individuals would be the violation, "
        "not the fix.</p>"
    )

    # (e) corrections policy + public log (neutrality armor: corrections are dated posts, never silent edits)
    parts.append("<h2 id='corrections'>Corrections</h2>")
    parts.append(
        f"<p>{esc(public_strings.CITATION_PROMISE)} "
        "If a distilled line ever misquotes or miscounts, it is an instrument defect. Corrections are "
        "logged against the affected day, and that day's published record is kept as it was. Every correction "
        "is a dated public entry below, never a silent edit, and the number of corrections is published here.</p>"
    )
    n_corr = len(CORRECTIONS)
    if not n_corr:
        parts.append(
            "<p class='muted'>Corrections to date: <strong>0</strong>. No published line has yet required a "
            "correction. The first that does appears here — dated, with the affected day and the fix.</p>"
        )
    else:
        parts.append(f"<p>Corrections to date: <strong>{n_corr}</strong>.</p>")
        parts.append('<div class="scroll"><table><thead><tr><th>Logged</th><th>Affected day</th>'
                     "<th>What</th><th>Status</th></tr></thead><tbody>")
        for c in sorted(CORRECTIONS, key=lambda c: c.get("logged", ""), reverse=True):
            parts.append(
                "<tr><td class='mono'>{logged}</td><td class='mono'>{day}</td><td>{what}</td>"
                "<td>{status}</td></tr>".format(
                    logged=esc(c.get("logged", "")), day=esc(c.get("day", "—")),
                    what=(f'<a href="corrections/{esc(c.get("correction_id"))}.html">'
                          f'{esc(c.get("description", ""))}</a>'),
                    status=esc(c.get("status", "open")),
                )
            )
        parts.append("</tbody></table></div>")

    # (f) data downloads pointer
    parts.append("<h2>Data</h2>")
    parts.append(
        f"<p>The derived JSON that powers this site is committed to the project's "
        f"<a href='{esc(config.REPO_URL)}'>public source repository</a>. "
        f"{esc(public_strings.ROLLING_RELEASE_NOTE)} "
        f"<a href='{esc(config.REPO_URL)}/releases/tag/data-latest'>Open the data release.</a></p>"
    )
    parts.append(f"<p>{esc(public_strings.WITHOUT_SALT_NOTE)}</p>")
    parts.append(
        "<p><strong>Source links and the archive.</strong> Each receipt links to the member's own .gov release "
        "and, alongside it, to the Wayback Machine at the release's date. OnScript does not ask the Wayback "
        "Machine to capture a page, so a capture may not exist. Member sites migrate and delete, so a live link "
        "can stop working. The words quoted on a day page are kept in that day's record in the source "
        "repository. The full text of a release is held only in "
        "the rolling data release above, which follows the upstream mirror, so a release changed or withdrawn "
        "after it was cited may no longer be there as it was.</p>"
    )

    # The Concordance (1.4 / R4) — described here only once released, so the Methodology never
    # documents a page the reader can't see (dark until FEATURES["concordance"]).
    if config.feature_on("concordance"):
        parts.append("<h2>The Concordance (per-member on-script index)</h2>")
        parts.append(
            "<p>The <a href='concordance.html'>Concordance</a> reports, for each member with enough solo "
            f"releases to be scored (at least {esc(config.CONCORDANCE_MIN_STATEMENTS)}), the share of those "
            "releases that used a phrase <strong>their party genuinely converged on</strong> — one that at "
            f"least {esc(config.CONCORDANCE_PEAK_FLOOR)} members reached for on a single day. That "
            "coordination floor matters: without it, generic political language a handful of offices happen "
            "to share would count, and nearly every member would read as 100&percnt; on-script — a "
            "measurement artifact, not a finding. Three more rules keep it honest: <strong>official names "
            "are excluded</strong> (a bill title or committee name is not a talking point, so typing one is "
            "never scored as on-script); <strong>joint and co-signed releases are excluded</strong> (that is "
            "coordination, not a member's own voice); and every score is shown with its raw counts and "
            "receipts, so a small sample can't hide behind a percentage. It is a descriptive overlap, applied "
            "identically to both parties — never a claim about motive, direction, or who influenced whom.</p>")

    # The Unison & The Void (1.5 / R2) — described here only once released (dark until FEATURES["awards"]).
    if config.feature_on("awards"):
        parts.append("<h2>The Unison &amp; The Void (weekly awards)</h2>")
        parts.append(
            "<p>The <a href='awards.html'>Unison &amp; the Void</a> are two symmetric weekly awards, "
            "picked by the data on identical rules for both parties — the replacements for a "
            "member-level &ldquo;most on-script&rdquo; award, which we dropped because it shames "
            "individuals for a measurement that is really about chamber, tenure, and bill-naming. "
            "<strong>The Unison</strong> is a phrase award: each party&rsquo;s single largest "
            f"<em>office-share</em> phrase over the week — of the offices that published a solo release on "
            f"a given day, the share that used one exact phrase (only days with at least "
            f"{esc(config.UNISON_MIN_ACTIVE)} active offices are eligible, so a quiet day can&rsquo;t win). "
            "Official names are excluded (naming a bill is not a talking point), joint releases are "
            "excluded (that is coordination, not one office&rsquo;s wording), and every card shows its raw "
            "numerator and denominator. <strong>The Void</strong> is a topic award drawn from the absence "
            "map: the week&rsquo;s loudest silence in both directions — what the news carried that neither "
            "party would touch, and what a party pushed that the news ignored. When the absence map has no "
            "scored board for the week, The Void is shown as unavailable rather than invented — a gap is "
            "never reported as a silence. No award names an individual member; the unit is the phrase or "
            "the topic, and each is a descriptive overlap, not a claim about motive.</p>")

    return "".join(parts)


VOICE_SHARE_WINDOW_DAYS = 30


def voice_share(days) -> dict:
    """Whose text each party line on the day pages is, counted from the day records through the same
    render-time corrections the pages apply:
    {"through", "lines", "model", "withheld", "recent_days", "recent_lines", "recent_model"}."""
    counted = []
    for day, data in days:
        if not has_daily_lines(data):
            continue
        shown = []
        for party in config.COMPOSITE_PARTIES:
            if not isinstance((data.get("daily_lines") or {}).get(party), dict):
                continue
            line, _tps, state = privacy_correct_line(party, data)
            withheld = (state == "withheld" or not isinstance(line, dict)
                        or distill.state_for_line(line) == "withheld_verifier_failure")
            shown.append("withheld" if withheld else
                         "model" if line.get("generator") in PRODUCTION_GENERATORS else "template")
        counted.append((day, shown))
    lines = [kind for _day, shown in counted for kind in shown]
    recent = [kind for _day, shown in counted[-VOICE_SHARE_WINDOW_DAYS:] for kind in shown]
    return {
        "through": counted[-1][0] if counted else None,
        "lines": len(lines), "model": lines.count("model"), "withheld": lines.count("withheld"),
        "recent_days": len(counted[-VOICE_SHARE_WINDOW_DAYS:]),
        "recent_lines": len(recent), "recent_model": recent.count("model"),
    }


def _voice_share_sentence(share: dict) -> str:
    if not share["lines"]:
        return ""
    template = share["lines"] - share["model"] - share["withheld"]
    return (f'Of the {share["lines"]} party lines on the day pages through {esc(share["through"])}, '
            f'{share["model"]} ({round(100 * share["model"] / share["lines"])}%) are a language model&rsquo;s '
            f'text, {template} are a fixed template&rsquo;s, and {share["withheld"]} are withheld. In the '
            f'latest {share["recent_days"]} published days, {share["recent_model"]} of '
            f'{share["recent_lines"]} are the model&rsquo;s. ')


def about_body():
    parts = ["<h1>About OnScript</h1>"]
    parts.append(f'<p class="subhead">{esc(public_strings.PRODUCT_PROMISE)}</p>')
    parts.append(f'<p>{esc(public_strings.OBSERVATION_SCOPE)}</p>')
    parts.append('<p class="subhead">Daily readings are also available in the <a href="feed.xml">Atom feed</a>.</p>')
    parts.append(
        "<p><strong>Compression, not parody.</strong> OnScript ingests what elected U.S. officials publicly say "
        "and distills each party's real talking points into one composite voice. The comedy, where there is any, "
        "is emergent: the source material is real, and we never editorialize. We are analysis of speech, not a "
        "substitute for it.</p>"
    )
    parts.append(
        "<p><strong>The data is the story.</strong> When offices converge on the same phrase within a day, "
        "that convergence is the measurement. We record it; we "
        "do not assert its cause. We record the days each phrase appears in the releases we hold and plot its "
        "adoption curve.</p>"
    )
    parts.append(
        f"<p><strong>Citation-backed.</strong> {esc(public_strings.CITATION_PROMISE)}</p>"
    )
    parts.append(
        f"<p><strong>A symmetric instrument.</strong> {esc(public_strings.SYMMETRY_PROMISE)} "
        "See the <a href='methodology.html'>Methodology</a> page.</p>"
    )
    parts.append("<h2>Who operates OnScript</h2>")
    parts.append(
        "<p>OnScript is built and operated by <strong>Michael King</strong> as an independent project. It is not "
        "affiliated with any party, campaign, committee, PAC, or newsroom. It accepts <strong>no political money — "
        "ever</strong>, from any party, campaign, committee, or PAC; any philanthropic or infrastructure grant it "
        "ever accepts will be disclosed on this page. "
        "<strong>The operator's personal political views appear nowhere on this instrument</strong> — not in the "
        "composites, not on the accounts, not in the rankings. The instrument is symmetric by construction; if it "
        "is ever caught being otherwise, that is a bug, and the fix is logged in public. This page is the "
        "operator disclosure of record.</p>"
    )
    parts.append(
        "<p><strong>Contact &amp; corrections</strong> run through the corrections process on the "
        f"<a href='methodology.html'>Methodology</a> page and the project's "
        f"<a href='{esc(config.REPO_URL)}'>public source repository</a> — every correction is a dated public entry, "
        "never a silent edit. OnScript has no comment section and solicits no engagement; it broadcasts a "
        "measurement and links its receipts.</p>"
    )
    # docs/39 H1. The instrument had no address: the corrections process assumed a GitHub account,
    # and the bot accounts have DMs off. The constant is the whole switch: empty it and this
    # paragraph disappears, with no flag, no template branch and no second place to look.
    if config.CONTACT_EMAIL:
        parts.append(
            f"<p>A reader who is not a GitHub user can write to "
            f"<a href='mailto:{esc(config.CONTACT_EMAIL)}'>{esc(config.CONTACT_EMAIL)}</a>. "
            "Corrections sent there are logged publicly like any other; the instrument does not "
            "take private corrections.</p>"
        )
    # S67-4d. Article XVII: the site now loads one script, so the site now says so, on the page
    # that carries its disclosures rather than only in a footer line.
    parts.append(
        f"<p><strong>Visit counting.</strong> {esc(public_strings.ANALYTICS_DISCLOSURE)} The script "
        "is served from this domain by the host; there is no third-party request on any page, no "
        "advertising, and no comment or engagement surface anywhere on the instrument.</p>"
    )
    parts.append("<h2>The accounts</h2>")
    parts.append(
        "<p>Two accounts publish automated measurements and composites on Bluesky, one per party. "
        "The house account publishes project announcements:</p>"
    )
    parts.append(
        "<ul class='tight'>"
        "<li><strong><a href='https://bsky.app/profile/blue.onscript.news'>blue.onscript.news</a></strong> — "
        "the composite voice of Democratic members of Congress</li>"
        "<li><strong><a href='https://bsky.app/profile/red.onscript.news'>red.onscript.news</a></strong> — "
        "the composite voice of Republican members of Congress</li>"
        "<li><strong><a href='https://bsky.app/profile/onscript.news'>onscript.news</a></strong> — "
        "the house account for releases and instrument notices</li>"
        "</ul>"
    )
    parts.append(
        f"<p>The composite accounts post threads about published days, labeled "
        f"{esc(public_strings.POST_MEASUREMENT_LABEL)}. A day can go without a thread; the "
        "<a href='posts.html'>post archive</a> lists what was posted. "
        "They follow only the other OnScript accounts and never like or repost; their bios point here for "
        "disclosure.</p>"
    )
    parts.append("<h2>How it's built</h2>")
    parts.append(
        "<p>Three layers, in order: (1) a <strong>deterministic phrase engine</strong> that measures which exact "
        "phrases spread across members and on which days; (2) an <strong>LLM voice</strong> that renders "
        "the day's measured clusters into one composite paragraph, permitted to use only the code-computed clusters "
        "and code-computed numbers; and (3) a <strong>deterministic verifier</strong> that blocks any line whose "
        "quotes or counts don't check out against the source.</p>"
    )
    parts.append(
        f"<p>The <a href='{esc(config.REPO_URL)}'>source repository</a> and the rolling "
        f"<a href='{esc(config.REPO_URL)}/releases/tag/data-latest'>data release</a> are public so the "
        f"instrument can be inspected. {esc(public_strings.WITHOUT_SALT_NOTE)}</p>"
    )
    parts.append(
        '<div class="banner">Disclosure: the composite voice does not write every line. '
        f"{_voice_share_sentence(voice_share(all_day_files()))}"
        "The template is a <strong>deterministic fallback</strong> that code fills with the day's counts and "
        "quotes. It is used when no phrase qualifies, when the model is not called, when the model's text fails "
        "a publication check, and when a stored line no longer meets a current rule. Each day's page is plainly labeled with which one "
        "wrote each line, and the same checks apply to both.</div>"
    )
    return "".join(parts)


# ---------------------------------------------------------------------------
# Signed post archive (§Session-8): the on-domain mirror of every posted thread — forgery defense.
# ---------------------------------------------------------------------------
def posted_threads() -> list:
    """Post-manifest records classified by what the manifest can actually authenticate."""
    out = []
    mdir = DERIVED / "manifest"
    if not mdir.exists():
        return out
    for p in sorted(mdir.glob("post-*.json")):
        m = _load_json(p)
        if not isinstance(m, dict):
            continue
        for r in (m.get("results") or []):
            if not isinstance(r, dict):
                continue
            posted = r.get("posted") is True
            partial = r.get("partial") is True
            root_uri = r.get("root_uri") if isinstance(r.get("root_uri"), str) else ""
            root_uri = root_uri.strip()
            if not (posted or partial):
                continue
            if partial and root_uri:
                status = "partial"
            elif posted and root_uri:
                status = "authenticated"
            else:
                status = "unverifiable"
            out.append({"day": m.get("day"), "generated_at": m.get("generated_at"),
                        "party": r.get("party"), "thread": r.get("thread") or [],
                        "root_uri": root_uri, "status": status})
    out.sort(key=lambda r: (str(r.get("day")), str(r.get("party"))), reverse=True)
    return out


def _bsky_web_url(uri):
    """at://did/app.bsky.feed.post/rkey -> https://bsky.app/profile/did/post/rkey (best-effort)."""
    if isinstance(uri, str) and uri.startswith("at://"):
        rest = uri[len("at://"):]
        did, sep, tail = rest.partition("/app.bsky.feed.post/")
        if sep and did and tail:
            return f"https://bsky.app/profile/{did}/post/{tail}"
    return None


# As posted, on the day ("Today 96 of us released statements") or later ("On <date> 96 of us ...").
_POSTED_COUNT_UNIT = re.compile(r"\b\d+ of us released statements\b")
# Threads before earlier_use existed gave a first date or office that looked back only to January 2025.
# "(first recorded since January 2025 ..." is the wording that says so, and needs no note.
_POSTED_FIRST_USE = re.compile(r"\bfirst recorded (?!since January 2025)", re.IGNORECASE)


def posts_log_body(threads) -> str:
    parts = ["<h1>Posted threads &mdash; signed archive</h1>"]
    parts.append(
        '<p class="subhead">This archive reflects the posting manifests available when this page was built. '
        "A complete entry with a Bluesky root link is the authenticated record. A same-run refresh failure "
        "can delay a new entry until the next build; partial and unverifiable records are labeled and never "
        "presented as complete. The accounts never reply, like, or repost outside their published threads.</p>"
    )
    if not threads:
        parts.append('<p class="muted">No posts recorded in this build.</p>')
        return "".join(parts)
    for t in threads:
        party = t.get("party")
        status = t.get("status") or ("authenticated" if t.get("root_uri") else "unverifiable")
        head = (f'<span class="pill {esc(party)}">{esc(party)}</span> <strong>{esc(t.get("day"))}</strong> '
                f'<span class="faint">&middot; {esc(t.get("generated_at"))}</span>')
        web = _bsky_web_url(t.get("root_uri"))
        link = f' &middot; <a href="{esc(web)}" rel="nofollow noopener">on Bluesky</a>' if web else ""
        if status == "authenticated":
            badge = ' &middot; <strong>authenticated</strong>'
            body = "".join(f'<div class="quote">{esc(p)}</div>' for p in (t.get("thread") or []))
            if _POSTED_COUNT_UNIT.search(" ".join(str(p) for p in (t.get("thread") or []))):
                body += f'<p class="muted"><small>{esc(public_strings.POSTED_COUNT_UNIT_NOTE)}</small></p>'
            if _POSTED_FIRST_USE.search(" ".join(str(p) for p in (t.get("thread") or []))):
                body += f'<p class="muted"><small>{esc(public_strings.POSTED_FIRST_USE_NOTE)}</small></p>'
        elif status == "partial":
            badge = ' &middot; <strong>partial</strong>'
            body = ('<p class="muted"><small>The root is live, but this manifest does not prove that the '
                    'intended replies were all posted. Only the root link is shown.</small></p>')
        else:
            badge = ' &middot; <strong>unverifiable</strong>'
            body = ('<p class="muted"><small>The manifest reports a post but records no root URI, so no '
                    'thread text is presented as authenticated.</small></p>')
        parts.append(f'<div class="receipt"><div class="rhead">{head}{badge}{link}</div>{body}</div>')
    return "".join(parts)


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
SLUGS_WITH_PAGES = phrase_page_slugs()
_POSTED_THREADS = posted_threads()
HAS_POSTS = bool(_POSTED_THREADS)


# ---------------------------------------------------------------------------
# Essays (S67-7a): the editorial surface, unlinked and unwritten while empty
# ---------------------------------------------------------------------------
# CONTENT IS THE GATE, not a FEATURES flag. An empty essays index is worse than no essays index:
# it is a promise with nothing behind it, and it gets crawled, shared and cached in that state. So
# zero essays means zero bytes and no nav link, exactly like posts.html before the first thread
# (§Session-8). The first commit that adds a file under content/essays/ turns the surface on, which
# makes publishing an essay one act instead of two.
ESSAYS_DIR = config.REPO_ROOT / "content" / "essays"

# R-74.3 (S74-8): publication is by DATE GATE. An essay whose `date` is after the product day is
# not loaded at all, so it has no page, no index row, no sitemap entry, no nav link and no copied
# figure; it appears in the first render whose product day reaches its date, with no further act.
# load_essays is the only reader of content/essays, so gating here gates every surface. The date
# must be an ISO day: one the gate cannot compare is skipped and logged rather than published early.
# Day one meets no legacy state (docs/37 §4): the one committed essay is dated 2026-08-19.
_ESSAY_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def essay_gate_day() -> str:
    """The day the essay gate compares against. A function, not a constant, so a test can rebind
    it and a long-lived process never freezes an import-time clock.

    Today in New York, not the product day. The product day is yesterday, because a day's
    statements are measured after the day ends; an essay is dated the day it is meant to be read.
    Gating on the product day published every essay one day late (S74-8 report)."""
    return util.product_day(datetime.now(timezone.utc) + timedelta(days=1))


def essay_is_due(essay: dict, product_day: str) -> bool:
    """True when the essay's date is on or before ``product_day``. Raises nothing: a date the gate
    cannot read is not due."""
    date = str(essay.get("date") or "")
    return bool(_ESSAY_DATE.fullmatch(date)) and date <= product_day


def load_essays(directory: Path | None = None, *, product_day: str | None = None) -> list[dict]:
    """Authored essays dated on or before the product day, newest first. Authored JSON, not
    derived output: prose is Michael's.

    ``product_day`` defaults to essay_gate_day() (util.product_day()); an essay dated after it is
    not loaded (R-74.3). A malformed FILE is skipped (a half-written essay is not worth a failed
    render), but a malformed ``figures`` entry raises here, before anything renders (see
    essay_figures()). Figures are validated for gated essays too, so a bad one fails the commit that
    adds it rather than the morning it comes due."""
    directory = ESSAYS_DIR if directory is None else Path(directory)
    gate = essay_gate_day() if product_day is None else str(product_day)
    out = []
    if directory.exists():
        for path in sorted(directory.glob("*.json")):
            essay = _load_json(path)
            if isinstance(essay, dict) and essay.get("title") and essay.get("date"):
                essay.setdefault("slug", path.stem)
                essay_figures(essay)          # validate at load: a bad src never reaches a renderer
                if not essay_is_due(essay, gate):
                    if not _ESSAY_DATE.fullmatch(str(essay.get("date"))):
                        print(f"[essay-gate] {path.name}: date {essay.get('date')!r} is not "
                              f"YYYY-MM-DD; not loaded", flush=True)
                    continue
                out.append(essay)
    out.sort(key=lambda e: (str(e.get("date") or ""), str(e.get("slug") or "")), reverse=True)
    return out


def _essay_labels(labels) -> str:
    """The standing labels row. An unknown label still renders, with no invented explanation."""
    chips = []
    for label in labels or []:
        meaning = public_strings.ESSAY_LABELS.get(str(label))
        chips.append(
            f'<li><strong>{esc(label)}</strong>'
            + (f' <span class="faint">{esc(meaning)}</span>' if meaning else "")
            + "</li>"
        )
    if not chips:
        return ""
    return f'<ul class="elabels">{"".join(chips)}</ul>'


def _essay_receipts(receipts) -> str:
    """The receipts section: member, date, and a link, on the same pattern as a phrase page.

    Metadata only, and every URL goes through the same scheme whitelist and escaping the live
    citation paths use, because essay JSON is authored by hand and a hand can type anything."""
    rows = []
    for receipt in receipts or []:
        if not isinstance(receipt, dict):
            continue
        url = _safe_http_url(receipt.get("url"))
        who, when = receipt.get("member"), receipt.get("date")
        if not url or not who or not when:
            continue
        # A member release on a .gov host gets the same Wayback fallback a phrase page gives it
        # (§Session-8): essays cite releases from 2013 on, and a retired member's site is often gone.
        # Record receipts (commits, our own manifests) are not archived pages, so they get none.
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        archived = (f' &middot; <a href="{esc(_wayback_url(url, when))}" rel="nofollow noopener">{public_strings.WAYBACK_LINK_LABEL}</a>'
                    if host.endswith(".gov") else "")
        rows.append(
            '<div class="receipt"><div class="rhead">'
            f'{esc(who)} &middot; {esc(when)} &middot; '
            f'<a href="{esc(url)}" rel="nofollow noopener">source</a>{archived}</div>'
            + (f'<div class="rtopics">{esc(receipt.get("note"))}</div>'
               if receipt.get("note") else "")
            + "</div>"
        )
    if not rows:
        return ""
    return ('<div class="receipts"><div class="rlabel">Receipts</div>'
            + "".join(rows) + "</div>")


# --- Essay figures (S72) -----------------------------------------------------------------------
# A figure is a committed image on a path this repository owns, placed between two body blocks, with
# an escaped caption and an optional outbound link. It is never an iframe, never a script, never a
# remote src: the Flourish race is LINKED and what sits on the page is a thumbnail we committed. An
# instrument that imports someone else's JavaScript hands its critics a tampering story for free.
#
# The two failure modes are deliberately asymmetric:
#   * malformed METADATA raises at load time. It is a typo in a hand-written file, and both silent
#     alternatives are worse — publish a page that quietly lost its evidence, or copy an arbitrary
#     file out of the machine into the public tree.
#   * a missing FILE logs loudly and skips that one figure; the page still renders. Same posture as
#     the favicon and the other optional brand assets: optional chrome cannot cost the render.
# Day one the gate meets no legacy state (docs/37 §4): `figures` is a new optional key, no committed
# essay carried one before this change, and an essay without it renders exactly as it did.
FIGURE_SRC_PREFIX = "figures/"
FIGURE_SUFFIXES = (".svg", ".png", ".jpg", ".jpeg", ".webp")
# One file name, no separator and no scheme: "../x.svg", "figures/../x.svg", "https://evil/x.png"
# and "data:image/png;base64,x" all fail this before anything opens a file.
_FIGURE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def essay_figures_dir() -> Path:
    """Where figure files live. Derived at call time from ESSAYS_DIR rather than frozen at import,
    because the essays directory is rebindable and the two must never point at different trees."""
    return ESSAYS_DIR / "figures"


def _essay_figure_name(src, slug: str) -> str:
    """The bare file name for an authored ``src``, or raise. Fail-closed; see the block above."""
    text = str(src or "")
    if not text.startswith(FIGURE_SRC_PREFIX):
        raise ValueError(f"essay {slug!r}: figure src must start with {FIGURE_SRC_PREFIX!r}, "
                         f"got {text!r}")
    name = text[len(FIGURE_SRC_PREFIX):]
    if not _FIGURE_NAME.fullmatch(name):
        raise ValueError(f"essay {slug!r}: figure src must name one file inside "
                         f"{FIGURE_SRC_PREFIX!r} (letters, digits, dot, dash, underscore; no path "
                         f"separator, no scheme), got {text!r}")
    if not name.lower().endswith(FIGURE_SUFFIXES):
        raise ValueError(f"essay {slug!r}: figure src must be one of {FIGURE_SUFFIXES}, "
                         f"got {text!r}")
    return name


def essay_figures(essay: dict) -> list[dict]:
    """This essay's figures, validated and in authored order. Raises on anything malformed.

    Called once at load and once at render, so there is one validator and no weaker second path."""
    slug = str(essay.get("slug") or essay.get("title") or "?")
    blocks = len(essay.get("body") or [])
    out = []
    for figure in essay.get("figures") or []:
        if not isinstance(figure, dict):
            raise ValueError(f"essay {slug!r}: every figure is an object, got {figure!r}")
        name = _essay_figure_name(figure.get("src"), slug)
        after = figure.get("after_block")
        # An out-of-range position is refused rather than clamped: a figure silently rendered at the
        # end of the piece, or not at all, is an unnoticed editorial change.
        if not isinstance(after, int) or isinstance(after, bool) or not 0 <= after < blocks:
            raise ValueError(f"essay {slug!r}: figure {name!r} needs after_block within "
                             f"0..{blocks - 1}, got {after!r}")
        alt = str(figure.get("alt") or "").strip()
        if not alt:
            raise ValueError(f"essay {slug!r}: figure {name!r} needs alt text")
        authored_link = figure.get("link")
        link = _safe_http_url(authored_link)
        # The scheme whitelist decides, and a rejected link RAISES rather than vanishing: a dropped
        # outbound reference looks identical to an essay that never had one.
        if authored_link and not link:
            raise ValueError(f"essay {slug!r}: figure {name!r} link is not http(s): "
                             f"{authored_link!r}")
        out.append({"name": name, "src": FIGURE_SRC_PREFIX + name, "after_block": after,
                    "alt": alt, "caption": str(figure.get("caption") or "").strip(), "link": link})
    return out


def _essay_figure(figure: dict) -> str:
    """One rendered figure, or "" when its file is absent (skip-and-log). Metadata was validated at
    load, so everything interpolated here is either a checked file name or an escaped string."""
    source = essay_figures_dir() / figure["name"]
    if not source.is_file():
        print(f"[essay-figure] missing, skipped (skip-and-log): {source}", flush=True)
        return ""
    img = f'<img src="{esc(figure["src"])}" alt="{esc(figure["alt"])}">'
    if figure["link"]:
        img = f'<a href="{esc(figure["link"])}" rel="nofollow noopener">{img}</a>'
    caption = f'<figcaption>{esc(figure["caption"])}</figcaption>' if figure["caption"] else ""
    return f'<figure class="essay-figure">{img}{caption}</figure>'


def essay_body(essay: dict) -> str:
    """One essay. Every field is escaped: this is authored content, not a template to trust."""
    parts = [f'<h1>{esc(essay.get("title"))}</h1>']
    if essay.get("dek"):
        parts.append(f'<p class="subhead">{esc(essay["dek"])}</p>')
    byline = essay.get("byline") or SITE_AUTHOR
    parts.append(f'<p class="muted"><small>By {esc(byline)} &middot; {esc(essay.get("date"))}</small></p>')
    parts.append(_essay_labels(essay.get("labels")))
    after_block: dict[int, list[dict]] = {}
    for figure in essay_figures(essay):
        after_block.setdefault(figure["after_block"], []).append(figure)
    for index, block in enumerate(essay.get("body") or []):
        text = str(block or "")
        if text.startswith("## "):
            parts.append(f"<h2>{esc(text[3:].strip())}</h2>")
        elif text.strip():
            parts.append(f"<p>{esc(text)}</p>")
        for figure in after_block.get(index, ()):
            parts.append(_essay_figure(figure))
    parts.append(_essay_receipts(essay.get("receipts")))
    provenance = essay.get("provenance") or {}
    if provenance:
        rows = "".join(f"<dt>{esc(k)}</dt><dd class='mono'>{esc(v)}</dd>"
                       for k, v in sorted(provenance.items()))
        parts.append(f'<h2>Provenance</h2><dl class="kv">{rows}</dl>')
    parts.append(f'<p class="muted"><small>{esc(public_strings.ESSAY_STANDING_NOTE)}</small></p>')
    parts.append('<p style="margin-top:22px"><a href="index.html">&larr; All essays</a></p>')
    return "".join(parts)


def essays_index_body(essays: list[dict]) -> str:
    rows = []
    for essay in essays:
        rows.append(
            f'<li><a href="{esc(essay.get("slug"))}.html">{esc(essay.get("title"))}</a> '
            f'<span class="faint">{esc(essay.get("date"))}</span>'
            + (f'<div class="muted"><small>{esc(essay["dek"])}</small></div>'
               if essay.get("dek") else "")
            + "</li>"
        )
    return ("<h1>Essays</h1>"
            "<p class=\"subhead\">Longer pieces about what the instrument measured, each with its "
            "receipts and its standing labels.</p>"
            f'<ul class="elist">{"".join(rows)}</ul>')


ESSAYS = load_essays()
HAS_ESSAYS = bool(ESSAYS)


# --- The Archive (dark feature 1.1, docs/11) — 25-year era/month chapters + era fingerprints --------
def _load_chapters() -> list[dict]:
    """Every verifier-CLEAN chapter (the 1.1 release gate is 'zero uncited fragments' → only
    verifier.passed chapters render). Eras first (newest Congress first), then months."""
    out = []
    cdir = DERIVED / "chapters"
    if cdir.exists():
        for f in sorted(cdir.glob("*.json")):
            c = _load_json(f)
            if c and (c.get("verifier") or {}).get("passed"):
                out.append(c)
    out.sort(key=lambda c: (c.get("kind") != "era", -(c.get("congress") or 0),
                            c.get("label") or "", c.get("party") or ""))
    return out


def _fingerprint(top_phrases, k=5) -> str:
    items = "".join(
        f'<li>{esc(p.get("phrase"))} <span class="faint">&middot; {esc(p.get("peak_members"))} members, '
        f'first in this period {esc(p.get("first_date"))}</span></li>' for p in (top_phrases or [])[:k])
    return f"<ul>{items}</ul>" if items else '<p class="muted">—</p>'


def archive_index_body(chapters) -> str:
    eras = [c for c in chapters if c.get("kind") == "era"]
    by_congress: dict = {}
    for c in eras:
        by_congress.setdefault(c.get("congress"), {})[c.get("party")] = c
    parts = ["<h1>The Archive</h1>",
             '<p class="subhead">Twenty-five years of what each party said, distilled one Congress at a '
             'time. Every phrase count is computed by deterministic code from the raw record; the prose is '
             'a language model held to the same citation rule as everything else — and only verifier-clean '
             'chapters appear here.</p>',
             "<h2>Era fingerprints</h2>"]
    for cong in sorted(by_congress, reverse=True):
        d, r = by_congress[cong].get("D"), by_congress[cong].get("R")
        label = (d or r or {}).get("label", f"{cong}th Congress")
        parts.append(f"<h3>{esc(label)}</h3>")
        for party, ch in (("D", d), ("R", r)):
            head = (f'<a href="{esc(ch["id"])}.html">{esc((ch.get("stats") or {}).get("statements"))} '
                    f'statements &rarr;</a>' if ch else '<span class="muted">no verifier-clean chapter</span>')
            parts.append(f'<p><span class="pill {party}">{party}</span> {head}</p>')
            if ch:
                parts.append(_fingerprint((ch.get("stats") or {}).get("top_phrases")))
    months = [c for c in chapters if c.get("kind") == "month"]
    if months:
        links = " · ".join(f'<a href="{esc(c["id"])}.html">{esc(c.get("label"))} {esc(c.get("party"))}</a>'
                           for c in months)
        parts.append(f"<h2>Monthly chapters</h2><p class='subhead'>{len(months)} verifier-clean monthly "
                     f"distillations.</p><p class='muted'><small>{links}</small></p>")
    return "".join(parts)


def chapter_page_body(ch) -> str:
    stats = ch.get("stats") or {}
    party = ch.get("party")
    parts = ['<p class="muted"><a href="index.html">&larr; The Archive</a></p>',
             f'<h1>{esc(ch.get("label"))} <span class="pill {esc(party)}">{esc(party)}</span></h1>']
    for para in (ch.get("text") or "").split("\n"):
        if para.strip():
            parts.append(f"<p>{esc(para.strip())}</p>")
    tps = stats.get("top_phrases") or []
    if tps:
        rows = "".join(
            f"<tr><td>{esc(p.get('phrase'))}</td><td class='num'>{esc(p.get('peak_members'))}</td>"
            f"<td>{esc(p.get('peak_day'))}</td><td>{esc(p.get('first_date'))}</td></tr>" for p in tps)
        parts.append("<h2>Most synchronized phrases</h2><div class='scroll'><table><thead><tr><th>Phrase</th>"
                     "<th class='num'>Peak members</th><th>Peak day</th><th>First in this period</th></tr>"
                     f"</thead><tbody>{rows}</tbody></table></div>")
    parts.append(f'<p class="muted"><small>{esc(stats.get("statements"))} statements this era. Phrase figures '
                 f'deterministic; prose generator {esc(ch.get("generator"))} ({esc(ch.get("prompt_version"))}); '
                 "verifier: passed (zero uncited fragments).</small></p>")
    return "".join(parts)


# --- 1.2 The Silence Detector + "Shouting Into the Void" (dark, docs/11) --------------------------
def _silence_rows(rows, empty_msg) -> str:
    if not rows:
        return f'<p class="muted">{empty_msg}</p>'
    body = "".join(
        f'<tr><td>{esc(r.get("label") or r.get("topic"))}</td>'
        f'<td class="num">{esc(r.get("news_volume"))}</td>'
        f'<td class="num">{esc(r.get("D"))}</td><td class="num">{esc(r.get("R"))}</td></tr>' for r in rows)
    return ("<div class='scroll'><table><thead><tr><th>Topic</th><th class='num'>News volume</th>"
            "<th class='num'>D statements</th><th class='num'>R statements</th></tr></thead>"
            f"<tbody>{body}</tbody></table></div>")


def silence_board_body(board) -> str:
    """Both directions on one page — the release gate is that silence and its mirror ship together."""
    day = board.get("day")
    parts = [f"<h1>The absence map <span class='faint'>{esc(day)}</span></h1>",
             '<p class="subhead">Left: topics the day\'s news is full of that <em>neither</em> party\'s '
             'members will touch. Right: topics our members are pushing that the news isn\'t covering. '
             'Both are computed by deterministic code from one published topic list — the same seeds '
             'define the news query and our own match, so you can reproduce either claim.</p>']
    if not board.get("scored"):
        parts.append('<p class="muted"><strong>Not scored for this day.</strong> '
                     f'{esc((board.get("gates") or {}).get("note"))}</p>')
        return "".join(parts)
    parts.append("<h2>Nobody will say it</h2>")
    parts.append(_silence_rows(board.get("silent"), "No topic cleared the silence gate today."))
    parts.append("<h2>Shouting into the void</h2>")
    parts.append(_silence_rows(board.get("void"), "No topic cleared the void gate today."))
    ex = board.get("excluded") or []
    if ex:
        parts.append("<h3>Excluded from scoring</h3><ul>" + "".join(
            f'<li>{esc(e.get("topic"))} <span class="faint">&middot; {esc(e.get("reason"))}</span></li>'
            for e in ex) + "</ul>")
    g = board.get("gates") or {}
    parts.append('<p class="muted"><small>A gap is not a silence: a topic whose news pull failed, or a '
                 'day whose corpus is too thin or one-party, is excluded rather than reported as '
                 f'avoidance. Gates: news&ge;{esc(g.get("news_floor"))}, party quiet&le;'
                 f'{esc(g.get("quiet_max"))}, void&ge;{esc(g.get("void_min"))} with news&le;'
                 f'{esc(g.get("void_news_max"))}. News baseline: GDELT DOC 2.0 (CC-licensed, '
                 "reproducible).</small></p>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# 1.4 The Concordance (R4 / docs/21 §3.2) — the per-member on-script index. DARK until
# FEATURES["concordance"]. A reference INDEX (denominators every line, no motive claim, SPAN-gated,
# both parties together, receipts per named member) — NOT the single-winner author leaderboard /
# Ventriloquism Award that #143/R2 retired. Data (derived/concordance.json) is built every run; only
# this render is gated, so the flip is a pure release act.
# ---------------------------------------------------------------------------
def _member_label(m: dict) -> str:
    """Hardened member label from the concordance row. '(P-ST) · Chamber'."""
    name = member_name(m.get("bioguide"), m.get("name"), include_suffix=False)
    party, state, chamber = m.get("party"), m.get("state"), m.get("chamber")
    if party and state:
        suffix = f" ({esc(party)}-{esc(state)})"
    elif state:
        suffix = f" ({esc(state)})"
    else:
        suffix = ""
    ch = {"house": "House", "senate": "Senate"}.get(chamber or "", "")
    ch_html = f' <span class="faint">{ch}</span>' if ch else ""
    return f"{name}{suffix}{ch_html}"


def _concordance_column(party: str, rows: list, root: str) -> str:
    """One party's column of the Concordance: each named member's on-script share, ranked within the
    party, with the raw counts on every line and expandable receipts."""
    lis = []
    for m in rows:
        if not isinstance(m, dict):
            continue
        st, on = _num(m.get("statements")), _num(m.get("on_script"))
        pct = round(100 * float(m.get("index") or 0), 1)
        receipts = [r for r in (m.get("receipts") or []) if isinstance(r, dict)]
        rc = ""
        if receipts:
            items = []
            for r in receipts:
                url = _safe_http_url(r.get("url"))
                # The scheme whitelist stops javascript:, never a quote that ends the attribute.
                # Every sibling receipt path already escaped here; this one did not (docs/39 H4).
                link = f' <a href="{esc(url)}" rel="nofollow noopener">source</a>' if url else ""
                items.append(f'<li>&ldquo;{esc(r.get("phrase"))}&rdquo; '
                             f'<span class="faint">{esc(r.get("date"))}</span>{link}</li>')
            rc = (f'<details class="receipts"><summary>{len(receipts)} receipt'
                  f'{"" if len(receipts) == 1 else "s"}</summary><ul>{"".join(items)}</ul></details>')
        lis.append(f'<li><span class="pcount">{esc(pct)}%</span> '
                   f'<span class="faint">{esc(on)} of {esc(st)} statements</span> '
                   f'{_member_label(m)}{rc}</li>')
    body = "".join(lis) or '<li class="muted">No member reached the statement floor for this party.</li>'
    return (f'<div class="pcol"><h3><span class="pill {esc(party)}">{esc(party)}</span> '
            f'on-script share</h3><ol class="pcol-list">{body}</ol></div>')


def concordance_body(cdata: dict, depth: int = 0) -> str:
    """The Concordance page body (1.4 / R4). Every R4 guarantee is on the page: a denominator on every
    line, an explicit no-motive/no-prediction caveat, the SPAN-gate + joint-exclusion disclosure, both
    parties side by side, and the below-floor count named in aggregate (never a per-member zero)."""
    root = "../" * depth
    members = [m for m in (cdata.get("members") or []) if isinstance(m, dict)]
    win = cdata.get("window") or {}
    minst = cdata.get("min_statements")
    floor = cdata.get("peak_floor")
    parts = ["<h1>The Concordance</h1>"]
    parts.append(
        '<p class="subhead">For every member with at least '
        f'{esc(minst)} solo press releases in our corpus, the share of those releases that used a phrase '
        '<strong>their party genuinely converged on</strong> &mdash; one that at least '
        f'{esc(floor)} members reached for on a single day somewhere in our record. Official names (bill '
        'titles, committee names) are excluded, so naming a bill is never counted as being on-script.</p>')
    # R4: no predictive claim. State it plainly, on the page, before any number.
    parts.append(
        '<div class="banner">This is a descriptive measurement of <em>overlap</em> &mdash; not a claim '
        'about motive, direction, or influence. A high share means a member&rsquo;s own releases often '
        'reached for the same phrasing their party converged on; it does <strong>not</strong> mean they '
        'were told to, or that they led. Every score shows its raw counts so you can weigh the sample '
        'yourself.</div>')
    idxv = cdata.get("nomenclature_index_version")
    name_note = (f'the committed nomenclature index ({esc(idxv)})' if idxv
                 else 'the committed nomenclature index (none present in this build &mdash; no names excluded)')
    parts.append(
        f'<p class="muted"><small>Window: {esc(win.get("start"))} &rarr; {esc(win.get("end"))}. '
        f'Official-name exclusion uses {name_note}. Joint / co-signed releases are excluded &mdash; a '
        'signed-together letter is coordination, not a member&rsquo;s solo voice. Both parties are scored '
        'by the identical rule and shown together.</small></p>')
    cols = [_concordance_column(p, [m for m in members if m.get("party") == p], root)
            for p in config.COMPOSITE_PARTIES]
    parts.append(f'<div class="pcols">{"".join(cols)}</div>')
    excl = _num((cdata.get("counts") or {}).get("excluded_below_floor"))
    if excl:
        parts.append(
            f'<p class="muted"><small>{esc(excl)} member{"" if excl == 1 else "s"} had fewer than '
            f'{esc(minst)} solo releases and {"is" if excl == 1 else "are"} not scored here &mdash; too '
            'few statements for a stable share, and too few to cite. Omitted rather than shown at a noisy '
            'or zero score.</small></p>')
    parts.append(f'<p class="muted" style="margin-top:20px"><a href="{root}methodology.html">'
                 'How this is measured &rarr;</a></p>')
    return "".join(parts)


# ---------------------------------------------------------------------------
# 1.5 The Unison + The Void (R2 / docs/21 §3.2) — the symmetric weekly awards that replaced the killed
# Ventriloquism Award. DARK until FEATURES["awards"]. THE UNISON: each party's largest single-day
# office-share phrase (denominator on its face, SPAN-gated, phrase-level so no member is shamed). THE
# VOID: the window's loudest silence, both directions, from the 1.2 board (degrades honestly to
# unavailable). Data (derived/awards.json) is built every run; only this render is gated, so the flip is
# a pure release act.
# ---------------------------------------------------------------------------
def _unison_offices(row) -> str:
    """The offices that said it — the receipts for a Unison card (>= SYNC_MIN by construction)."""
    mem = [m for m in (row.get("members") or []) if isinstance(m, dict)]
    if not mem:
        return ""
    chips = []
    for m in mem:
        nm = member_name(m.get("bioguide"), m.get("name"), include_suffix=False)
        st = f' <span class="faint">({esc(m.get("state"))})</span>' if m.get("state") else ""
        chips.append(f"<li>{nm}{st}</li>")
    more = _num(row.get("members_more"))
    more_html = f'<li class="faint">+{esc(more)} more</li>' if more else ""
    n = _num(row.get("offices_using"))
    return (f'<details class="receipts"><summary>{esc(n)} office{"" if n == 1 else "s"} said it'
            f'</summary><ul>{"".join(chips)}{more_html}</ul></details>')


def _unison_phrase(row, root, slugs) -> str:
    ngram, slug = row.get("ngram", ""), row.get("slug", "")
    if slugs and slug in slugs:
        return f'<a href="{root}phrases/{esc(slug)}.html">{esc(ngram)}</a>'
    return esc(ngram)


def _unison_denoms(row, caucus) -> tuple:
    """(share_pct, denominator-on-its-face string) — offices-using / offices-active, plus the caucus."""
    using, active, day = _num(row.get("offices_using")), _num(row.get("offices_active")), row.get("day")
    share = round(100 * float(row.get("office_share") or 0), 1)
    shared = denominators.office_share(row.get("offices_using"), caucus)
    cd = (f" &middot; of {esc(shared['eligible'])} in the caucus"
          if shared["denominator_state"] == denominators.STATE_OK else "")
    return share, f"{esc(using)} of {esc(active)} offices that published on {esc(day)}{cd}"


def _unison_column(party, rows, caucus, root, slugs) -> str:
    """One party's Unison: the award (top office-share phrase) as a card, runners-up as a compact list."""
    rows = [r for r in (rows or []) if isinstance(r, dict)]
    head = f'<h3><span class="pill {esc(party)}">{esc(party)}</span> The Unison</h3>'
    if not rows:
        return (f'<div class="pcol">{head}<p class="muted">No phrase reached the office-share threshold '
                'for this party this week — no single-day unison cleared the floor.</p></div>')
    award = rows[0]
    share, denom = _unison_denoms(award, caucus)
    card = (f'<div class="banner"><span class="pcount">{esc(share)}%</span> office-share<br>'
            f'&ldquo;{_unison_phrase(award, root, slugs)}&rdquo;<br>'
            f'<span class="faint">{denom}</span>{_unison_offices(award)}</div>')
    extra = ""
    if len(rows) > 1:
        lis = []
        for r in rows[1:]:
            s, dn = _unison_denoms(r, caucus)
            lis.append(f'<li><span class="pcount">{esc(s)}%</span> '
                       f'&ldquo;{_unison_phrase(r, root, slugs)}&rdquo; '
                       f'<span class="faint">{dn}</span>{_unison_offices(r)}</li>')
        extra = ('<p class="faint" style="margin-top:10px">Also in unison this week</p>'
                 f'<ol class="pcol-list">{"".join(lis)}</ol>')
    return f'<div class="pcol">{head}{card}{extra}</div>'


def _void_table(rows, empty_msg) -> str:
    rows = [r for r in (rows or []) if isinstance(r, dict)]
    if not rows:
        return f'<p class="muted">{empty_msg}</p>'
    body = "".join(
        f'<tr><td>{esc(r.get("label") or r.get("topic"))}</td>'
        f'<td class="num">{esc(r.get("news_volume"))}</td>'
        f'<td class="num">{esc(r.get("D"))}</td><td class="num">{esc(r.get("R"))}</td>'
        f'<td class="faint">{esc(r.get("day"))}</td></tr>' for r in rows)
    return ("<div class='scroll'><table><thead><tr><th>Topic</th><th class='num'>News volume</th>"
            "<th class='num'>D statements</th><th class='num'>R statements</th><th>Day</th></tr></thead>"
            f"<tbody>{body}</tbody></table></div>")


def _void_section(void) -> str:
    parts = ["<h2>The Void</h2>"]
    if not void or not void.get("available"):
        note = (void or {}).get("note") or "The absence map has not been built for this window."
        return "".join(parts) + (f'<p class="muted"><strong>Unavailable this week.</strong> {esc(note)} '
                                 'This award appears once the absence map (the silence detector) is '
                                 'running for the window.</p>')
    parts.append(f'<p class="subhead">{esc(void.get("note"))}</p>')
    ls = void.get("loudest_silence")
    if ls:
        parts.append('<div class="banner">The week&rsquo;s loudest silence: <strong>'
                     f'{esc(ls.get("label") or ls.get("topic"))}</strong> was {esc(ls.get("news_volume"))} '
                     f'of the day&rsquo;s national news on {esc(ls.get("day"))}, and neither party would '
                     f'touch it (D {esc(ls.get("D"))}, R {esc(ls.get("R"))} statements).</div>')
    parts.append("<h3>Nobody would say it</h3>")
    parts.append(_void_table(void.get("silence_top"), "No topic cleared the silence gate this week."))
    parts.append("<h3>Shouting into the void</h3>")
    parts.append(_void_table(void.get("void_top"), "No topic cleared the void gate this week."))
    parts.append(f'<p class="muted"><small>Rolled up from {esc(_num(void.get("boards_scored")))} scored '
                 'daily absence-map boards in this window. A gap is never a silence: a day whose news pull '
                 'failed or whose corpus is too thin is excluded, never reported as avoidance.</small></p>')
    return "".join(parts)


def awards_body(adata, slugs_with_pages=None, depth: int = 0) -> str:
    """The Unison & The Void page (1.5 / R2). Symmetric by construction: both parties scored by one rule,
    every number carries its denominator, no individual member is named as a 'vessel' (the unit is the
    PHRASE / the TOPIC), and the award is explicitly a descriptive overlap — never a claim about motive."""
    root = "../" * depth
    adata = adata or {}
    win = adata.get("window") or {}
    # S74-11: the date-effective caucus only. The corpus-proxy "caucus" is never substituted for a
    # refused or missing date-effective count; a missing one renders the bare counts.
    caucus = adata.get("date_effective_caucus") or {}
    unison = adata.get("unison") or {}
    parts = ["<h1>The Unison &amp; The Void</h1>"]
    parts.append('<p class="subhead">Two symmetric awards, picked by the data on identical rules for both '
                 'parties. <strong>The Unison</strong>: each party&rsquo;s single most-synchronized phrase '
                 'of the week — of the offices that published a release that day, the share that reached '
                 'for one exact phrase. <strong>The Void</strong>: the week&rsquo;s loudest silence — what '
                 'the news was full of that neither party would touch.</p>')
    parts.append('<div class="banner">These are awards about <em>phrases and topics</em>, never about '
                 'individual members. A high office-share means many of a party&rsquo;s offices used the '
                 'same wording that day — a descriptive measurement of overlap, not a claim about motive '
                 'or who told whom. Every number shows its denominator.</div>')
    parts.append(f'<h2>The Unison <span class="faint">{esc(win.get("start"))} &rarr; '
                 f'{esc(win.get("end"))}</span></h2>')
    cols = [_unison_column(p, unison.get(p), caucus.get(p), root, slugs_with_pages)
            for p in config.COMPOSITE_PARTIES]
    parts.append(f'<div class="pcols">{"".join(cols)}</div>')
    ma = adata.get("min_active")
    idxv = adata.get("nomenclature_index_version")
    name_note = (f"the committed nomenclature index ({esc(idxv)})" if idxv
                 else "the committed nomenclature index")
    parts.append('<p class="muted"><small>Office-share = a party&rsquo;s offices using the phrase that day '
                 '&divide; its offices that published any solo release that day. Only days with at least '
                 f'{esc(ma)} active offices are eligible, so a quiet weekend can&rsquo;t win on a '
                 f'two-of-three share. Official names (bill titles, committee names) are excluded via '
                 f'{name_note}, so naming a bill is never a unison. Joint / co-signed releases are excluded '
                 '— that is coordination, not a single office&rsquo;s own wording. Both parties are scored '
                 'by the identical rule.</small></p>')
    parts.append(_void_section(adata.get("void")))
    parts.append(f'<p class="muted" style="margin-top:20px"><a href="{root}methodology.html">'
                 'How this is measured &rarr;</a></p>')
    return "".join(parts)


def status_body(model: dict) -> str:
    """Render a precomputed manifest-backed status model without calculating status values."""
    parts = ["<h1>Instrument status</h1>"]
    unknown = model.get("unknown_checks") or 0
    unknown_note = (f" ({unknown} check{'s' if unknown != 1 else ''} unknown)" if unknown else "")
    parts.append(f'<p><strong>Overall status:</strong> {esc(model.get("overall_status") or "unknown")}'
                 f'{esc(unknown_note)}</p>')
    streaks = model.get("streaks") or {}
    published, on_time = streaks.get("publication") or {}, streaks.get("publication_on_time") or {}
    caught_up = published.get("caught_up_days")
    late = (f', {esc(caught_up)} of them assembled afterwards in a catch-up' if caught_up else "")
    parts.append(
        f'<p><strong>Days in a row with a published record:</strong> {esc(published.get("value"))}{late}. '
        f'<strong>Days in a row published on time:</strong> {esc(on_time.get("value"))}. '
        f'<strong>Clean-run streak:</strong> {esc((streaks.get("clean_run") or {}).get("value"))} days. '
        f'<strong>Posting state:</strong> {esc(model.get("posting_state") or "unknown")}.</p>'
    )
    if on_time:
        parts.append(
            f'<p class="faint">On time means assembled within {esc(on_time.get("on_time_max_days"))} days of '
            f'the day measured, and not on one date together with '
            f'{esc((on_time.get("catch_up_batch_days") or 0) - 1)} or more other days.</p>'
        )
    parts.append(
        '<p class="subhead">Each operational value below names the manifest fields that supply it. '
        'An unavailable value is unknown, never green.</p>'
    )
    parts.append('<div class="receipts">')
    for check in model.get("checks") or []:
        value = "unavailable" if check.get("value") is None else str(check.get("value"))
        # A unit belongs to a reading. An unknown check has no reading, so it carries no unit.
        # This generalises the older "value is None" rule, which was the only way a check could
        # be unknown before the verifier-drop volume floor (S65) introduced a stated one.
        known = check.get("value") is not None and check.get("status") != "unknown"
        unit = f' {check.get("unit")}' if known else ""
        sources = ", ".join(
            f'{source.get("manifest")}:{source.get("field")}' for source in (check.get("sources") or [])
        ) or "source unavailable"
        parts.append(
            f'<div class="receipt"><div class="rhead">{esc(check.get("label"))}</div>'
            f'<div>{esc(value)}{esc(unit)} <span class="chip">{esc(check.get("status"))}</span></div>'
            f'<div class="faint">Source: {esc(sources)}</div></div>'
        )
    parts.append("</div>")
    windows = model.get("verifier_drop_windows") or {}
    if windows:
        parts.append("<h2>Verifier drop, by window</h2>")
        # R-74.32: both definitions, side by side, each with its own denominator (S74-20).
        parts.append(f'<p class="subhead">{esc(public_strings.VERIFIER_DROP_DEFINITION_NOTE)}</p>')
        parts.append('<table><thead><tr><th>Window</th><th>Dropped (three sources)</th>'
                     '<th>Proposed (three sources)</th><th>Rate</th>'
                     '<th>Quorum-short candidates</th><th>Rate counting every candidate '
                     '(definition before 2026-11-30)</th><th>Unmeasured days</th></tr></thead><tbody>')
        for key in ("latest", "seven_day", "thirty_day"):
            window = windows.get(key) or {}
            rate = "unavailable" if window.get("rate") is None else str(window.get("rate"))
            every = window.get("all_candidates") or {}
            every_txt = ("unavailable" if every.get("rate") is None else
                         f'{every.get("rate")} ({every.get("dropped")} of {every.get("offered")})')
            parts.append(
                f'<tr><td>{esc(key.replace("_", " "))} ({esc(str(window.get("window_days")))} day)</td>'
                f'<td>{esc(str(window.get("dropped")))}</td><td>{esc(str(window.get("offered")))}</td>'
                f'<td>{esc(rate)}</td><td>{esc(str(window.get("quorum_short_candidates")))}</td>'
                f'<td>{esc(every_txt)}</td><td>{esc(str(window.get("unmeasured_days")))}</td></tr>'
            )
        parts.append("</tbody></table>")
    parts.append("<h2>Provisional service targets</h2>")
    parts.append('<table><thead><tr><th>Check</th><th>Target</th><th>Unit</th><th>Status</th></tr></thead><tbody>')
    for row in model.get("slos") or []:
        parts.append(
            f'<tr><td>{esc(row.get("check"))}</td><td>{esc(row.get("target"))}</td>'
            f'<td>{esc(row.get("unit"))}</td><td>{esc(row.get("status"))}</td></tr>'
        )
    parts.append("</tbody></table>")
    parts.append(
        '<p class="muted"><small>These targets are provisional pending owner ratification. '
        'They do not change publication thresholds.</small></p>'
    )
    return "".join(parts)


ANNOTATION_PACKETS = ("michael-pass2",)
ANNOTATION_BUNDLE = config.REPO_ROOT / "evaluation" / "goldset" / "bundles" / "pilot"


def annotation_packet_slug(annotator: str) -> str:
    """The unlisted directory a packet is served from.

    Derived from the sealed sample so it is stable and auditable. This raises the cost of
    stumbling on the page; it is not access control, because the derivation lives in committed
    code in a public repository. The page carries nothing that is not already publishable under
    docs/35 §10.6.
    """
    seal = json.loads((config.REPO_ROOT / "evaluation" / "goldset" / "MANIFEST.json")
                      .read_text(encoding="utf-8"))["seal_hash"]
    return util.sha256_hex(f"annotation-packet\n{seal}\n{annotator}")[:16]


def annotation_packet_pages() -> list[str]:
    """Copy each annotation packet to its unlisted path. Returns the paths written.

    The served bytes are the committed bundle's bytes, copied rather than re-rendered, so the
    page a rater works and the artifact that publishes for replication cannot drift apart.
    """
    on = config.feature_on("annotation_packet")
    written: list[str] = []
    for annotator in ANNOTATION_PACKETS:
        rel = f"annotate/{annotation_packet_slug(annotator)}/index.html"
        target = OUT / rel
        # The flag switches both ways. A flag that only ever adds a page leaves the rater no way
        # to take a finished working sheet down again, and the build does not clear its output
        # tree, so turning it off has to remove the page explicitly.
        if not on:
            if target.is_file():
                target.unlink()
                if not any(target.parent.iterdir()):
                    target.parent.rmdir()
                print(f"annotation packet withdrawn: /{rel}", flush=True)
            continue
        source = ANNOTATION_BUNDLE / f"{annotator}.app.html"
        if not source.is_file():
            print(f"annotation packet missing, skipped: {source}", flush=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        written.append(rel)
        print(f"unlisted annotation packet -> /{rel}", flush=True)
    return written


# Set by build_site once members/ has rendered: the nav never links a section that failed.
_MEMBERS_RENDERED = False


def withdraw_votes() -> None:
    """Remove the published votes pages. The build does not clear its output tree and site/public is served as it
    stands, so turning the flag off has to take the pages down, as the annotation packet does."""
    folder = OUT / "votes"
    if not folder.is_dir():
        return
    pages = [p for p in folder.glob("*.html") if re.fullmatch(r"index|(?:hr|s|hjres|sjres)\d+", p.stem)]
    for path in pages:
        path.unlink()
    if not any(folder.iterdir()):
        folder.rmdir()
    if pages:
        print(f"[words-votes] {len(pages)} page(s) withdrawn")


def render_votes() -> list[str]:
    """Write votes/index.html and one page per bill from the committed records. Returns the paths written.

    The privacy list is asked again here, because a record can be older than the list. A page whose record is
    gone is removed: this directory is served as it stands."""
    index = _load_json(DERIVED / "votes" / "index.json")
    if not index:
        print("[words-votes] no index yet, so no page is written")
        withdraw_votes()
        return []
    pages = {}
    for row in index["bills"]:
        record = _load_json(DERIVED / "votes" / "bills" / f"{row['bill']}.json")
        if not record:
            continue
        for vote in record["votes"]:
            for field in ("title", "described", "question"):
                if privacy.is_suppressed(vote.get(field) or ""):
                    vote[field] = ""
        for group in (g for member in record["members"] for g in member["groups"]):
            group["releases"] = [
                {"date": r["date"], "withheld": True}
                if any(privacy.is_suppressed(r.get(k) or "") for k in ("title", "url")) else r
                for r in group["releases"]]
        pages[f"votes/{row['bill']}.html"] = page(
            f"OnScript \u00b7 {record['label']}: words beside votes", votes_page.bill_body(record), depth=1,
            description=f"The official roll calls on {record['label']}, next to members' own releases that print its number.",
            path=f"votes/{row['bill']}.html")
        if privacy.is_suppressed(row.get("title") or ""):
            row["title"] = ""
    index["bills"] = [row for row in index["bills"] if f"votes/{row['bill']}.html" in pages]
    pages["votes/index.html"] = page(
        "OnScript \u00b7 Words beside votes", votes_page.index_body(index), depth=1,
        description="Official roll calls, next to members' own releases that print the bill's number.",
        path="votes/index.html")
    folder = OUT / "votes"
    folder.mkdir(parents=True, exist_ok=True)
    for path, content in pages.items():
        (OUT / path).write_text(content, encoding="utf-8")
    for old in folder.glob("*.html"):
        if f"votes/{old.name}" not in pages:
            old.unlink()
    return sorted(pages)


def build_site():
    global _CARD_INDEX, _MEMBERS_RENDERED
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "day").mkdir(parents=True, exist_ok=True)
    (OUT / "phrases").mkdir(parents=True, exist_ok=True)
    _CARD_INDEX = load_card_index()
    try:
        shutil.copyfile(FAVICON_SOURCE, OUT / "favicon.png")
    except Exception as e:  # skip-and-log: optional chrome cannot cost render 1 or the posting streak
        print(f"[favicon] skipped (skip-and-log): {e}")
    shutil.copyfile(SBOM_SOURCE, OUT / "sbom.spdx.json")

    # Art. XIII: delete contaminated phrase pages AND their rendered twins before anything renders.
    # A render-time SKIP is not enough — build_site only ever WRITES (nothing here unlinks) and
    # site/public is git-tracked and deployed, so a skipped page stays live at its public URL.
    purged = privacy.purge_derived()
    if purged:
        print(f"[privacy] purged {len(purged)} contaminated derived/rendered file(s)")

    written = []

    days = all_day_files()  # sorted ascending by day
    day_index = {d: data for d, data in days}
    day_order = [d for d, _ in days]
    # Read once; the exemplar picks and the phrase pages below share this list so they cannot see
    # two different corpora, and 625 small JSONs are not opened twice per render.
    records = phrase_records()
    slugs_with_pages = {slug for slug, _ in records} or SLUGS_WITH_PAGES

    # members/ : dark until FEATURES["member_pages"], and absent from the output while dark. First, because every
    # other page's nav links it, and only when it rendered.
    _MEMBERS_RENDERED = False
    if config.feature_on("member_pages"):
        from pipeline import member_site
        try:
            _MEMBERS_RENDERED = True         # the pages themselves carry the link too
            made = member_site.write_pages(OUT, DERIVED, page=page, safe_url=_safe_http_url, slugs=slugs_with_pages)
            _MEMBERS_RENDERED = bool(made)
            written += made
        except privacy.PrivacyGateError:
            raise
        except Exception as e:  # optional pages cannot cost the render
            _MEMBERS_RENDERED = False
            print(f"[members] skipped (skip-and-log): {type(e).__name__}")

    # The set of days that ACTUALLY get a page. Computed BEFORE index.html so the homepage can link
    # the previously published day — index.html is the only entry point into the day chain, and it
    # linked to none of it until this was hoisted above the index block.
    rendered = [(d, data) for d, data in days if has_daily_lines(data) or data.get("top_synchronized")]
    rendered_order = [d for d, _ in rendered]

    # ---- index.html (Today = most recent day WITH daily_lines) ----
    today_day = None
    for d, data in reversed(days):
        if has_daily_lines(data):
            today_day = d
            break
    if today_day is None and days:
        today_day = days[-1][0]  # fall back to most recent day at all

    if today_day is not None:
        data = day_index[today_day]
        # The day published before this one. today_day is normally the last rendered day, but the
        # fallback above can pick a day with no page at all — hence the guarded lookup, not [-2].
        try:
            _i = rendered_order.index(today_day)
            home_prev = rendered_order[_i - 1] if _i > 0 else None
        except ValueError:
            home_prev = rendered_order[-1] if rendered_order else None
        # R-36.4: compare the shown day to the expected latest complete day and the assemble
        # manifest's finalization state, so the homepage never labels a stale or degraded
        # reading as current.
        prod_day = util.product_day()
        manifest = _load_json(DERIVED / "manifest" / f"assemble-{today_day}.json") or {}
        reading = reading_state(
            today_day, prod_day, manifest,
            age_hours=_reading_age_hours(manifest.get("generated_at")),
            source_ok=has_daily_lines(data),
        )
        state = reading["state"]
        lag_days = reading["lag_days"]
        # The window ends at the day the homepage is SHOWING, not at wall-clock today: the render
        # must reproduce byte for byte whenever it is re-run for this reading (docs/37 rule 5).
        exemplars = adoption_exemplars(records, today_day)
        body = day_view_body(today_day, data, slugs_with_pages, depth=0,
                             prev_day=home_prev, is_today=True,
                             temporal_state=state, lag_days=lag_days, exemplars=exemplars)
        heading = "Today" if state == "today" else public_strings.temporal_heading(state)
        (OUT / "index.html").write_text(
            page(f"OnScript: {heading} ({today_day})", body, depth=0,
                 description=public_strings.day_tagline(today_day),
                 path="index.html", **_card_for(f"day/{today_day}")),
            encoding="utf-8",
        )
    else:
        (OUT / "index.html").write_text(
            page("OnScript", "<h1>OnScript</h1><p class='muted'>No day data is available yet.</p>", depth=0,
                 path="index.html"),
            encoding="utf-8",
        )
    written.append("index.html")

    # ---- day/<day>.html for every day (with daily_lines OR at least top_synchronized) ----
    # prev/next must reference only days that ACTUALLY get a page (a stub day with neither daily_lines
    # nor top_synchronized is skipped) — else the newest page links a 404 "next day". §Session-7 (D).
    for i, (d, data) in enumerate(rendered):
        prev_day = rendered_order[i - 1] if i > 0 else None
        next_day = rendered_order[i + 1] if i < len(rendered_order) - 1 else None
        body = day_view_body(d, data, slugs_with_pages, depth=1,
                             prev_day=prev_day, next_day=next_day, is_today=False)
        (OUT / "day" / f"{d}.html").write_text(
            page(f"OnScript · {d}", body, depth=1,
                 description=public_strings.day_tagline(d), path=f"day/{d}.html",
                 **_card_for(f"day/{d}")),
            encoding="utf-8",
        )
        written.append(f"day/{d}.html")

    # ---- day/index.html — the date archive ----
    # Built from the SAME `rendered` list the pages above come from, so the index can never list a
    # 404 or omit a live page (locked in tests/test_day_nav.py). Ungated: this is the table of
    # contents for pages that are already public, not a new feature.
    (OUT / "day" / "index.html").write_text(
        page("OnScript · Every published day", days_index_body(rendered), depth=1,
             description="Every day OnScript has published: composites, receipts, and synchronized phrases, by date.",
             path="day/index.html"),
        encoding="utf-8",
    )
    written.append("day/index.html")

    # ---- phrases/index.html ----
    top = _load_json(DERIVED / "phrases" / "top.json") or {}
    if not (top.get("by_peak") or top.get("by_velocity")):
        # A thin focus day leaves top.json empty; fall back to the most recent rendered day's top
        # phrases so the linked hub is never a blank page. §Session-7 (D).
        for d, data in reversed(rendered):
            ts = data.get("top_synchronized")
            if ts:
                top = {"day": d, "by_peak": ts, "by_velocity": []}
                break
    (OUT / "phrases" / "index.html").write_text(
        page("OnScript · Tracked phrases", phrases_index_body(top), depth=1,
             description="Adoption curves for shared political phrases, counted since January 2025.",
             path="phrases/index.html"),
        encoding="utf-8",
    )
    written.append("phrases/index.html")

    # ---- phrases/search.html (1.7b) — dark until FEATURES["phrase_search"] ----
    # Not written at all while dark: an unlinked page still gets crawled and shared, so "built dark"
    # has to mean absent from the output, not merely absent from the nav.
    if config.feature_on("phrase_search"):
        idx = phrase_search_index()
        (OUT / "phrases" / "search.html").write_text(
            page("OnScript · Phrase search", phrase_search_body(idx), depth=1,
                 description="Search tracked political phrases: public-window curves and conditional peak-day source receipts.",
                 path="phrases/search.html"),
            encoding="utf-8",
        )
        written.append("phrases/search.html")

    # ---- phrases/<slug>.html for every phrase page ----
    for slug, pdata in records:
        # Art. XIII belt to purge_derived's braces: a restored/re-generated JSON can never render.
        if privacy.is_suppressed(pdata.get("ngram") or ""):
            continue
        body = phrase_page_body(pdata, depth=1)
        (OUT / "phrases" / f"{slug}.html").write_text(
            page(f"OnScript · “{pdata.get('ngram')}”", body, depth=1,
                 description=f"Adoption curve for the phrase “{pdata.get('ngram')}”.",
                 path=f"phrases/{slug}.html", **_card_for(f"phrases/{slug}")),
            encoding="utf-8",
        )
        written.append(f"phrases/{slug}.html")

    # ---- concordance.html (1.4 The Concordance / R4) — dark until FEATURES["concordance"] ----
    # Not written at all while dark: an unlinked page is still crawlable/shareable, so "built dark"
    # means absent from the output, not merely absent from the nav (same rule as phrases/search.html).
    if config.feature_on("concordance"):
        cdata = _load_json(DERIVED / "concordance.json") or {}
        (OUT / "concordance.html").write_text(
            page("OnScript · The Concordance", concordance_body(cdata, depth=0), depth=0,
                 description="The per-member on-script index: each member's share of party-synchronized language, with receipts.",
                 path="concordance.html"),
            encoding="utf-8",
        )
        written.append("concordance.html")

    # ---- awards.html (1.5 The Unison + The Void / R2) — dark until FEATURES["awards"] ----
    # Not written at all while dark: an unlinked page is still crawlable/shareable, so "built dark"
    # means absent from the output, not merely absent from the nav (same rule as concordance.html).
    if config.feature_on("awards"):
        adata = _load_json(DERIVED / "awards.json") or {}
        (OUT / "awards.html").write_text(
            page("OnScript · The Unison & The Void", awards_body(adata, SLUGS_WITH_PAGES, depth=0), depth=0,
                 description="The week's symmetric awards: each party's most-synchronized phrase, and the loudest silence.",
                 path="awards.html"),
            encoding="utf-8",
        )
        written.append("awards.html")

    # ---- the Members half of phrases/search.html: dark until FEATURES["member_search"] ----
    # Written after every optional page, so `written` says which member pages this render really made.
    if config.feature_on("member_search") and config.feature_on("phrase_search"):
        try:
            from pipeline import member_search
            found = member_search.section(_load_json(DERIVED / member_search.FILENAME) or {},
                                          safe_url=_safe_http_url, written=written)
            (OUT / "phrases" / "search.html").write_text(
                page("OnScript · Search", phrase_search_body(idx, found), depth=1,
                     description="Search members of Congress and tracked political phrases.",
                     path="phrases/search.html"),
                encoding="utf-8")
        except Exception as e:  # optional: the phrase search written above stays as it is
            print(f"[member-search] skipped (skip-and-log): {type(e).__name__}")

    # ---- alarm.html (docs/40): dark until FEATURES["event_alarm"], and absent from the output while dark ----
    if config.feature_on("event_alarm"):
        (OUT / alarm_page.PATH).write_text(
            page("OnScript · Event alarm",
                 alarm_page.body(_load_json(alarm_page.RECORD_PATH), _load_json(DERIVED / "alarm" / "log.json") or {}),
                 depth=0, description="What the event alarm measures, how it did on past events, and when it sounded.",
                 path=alarm_page.PATH),
            encoding="utf-8")
        written.append(alarm_page.PATH)

    # ---- votes/ (words beside votes): dark, and absent from the output while dark ----
    if config.feature_on("words_beside_votes"):
        try:
            written.extend(render_votes())
        except Exception as e:  # noqa: BLE001  an optional section never costs the render
            print(f"[words-votes] pages skipped (skip-and-log): {type(e).__name__}")     # the log is public
    else:
        withdraw_votes()

    # ---- methodology.html ----
    (OUT / "methodology.html").write_text(
        page("OnScript · Methodology", methodology_body(), depth=0,
             description="The two-lane model, the nightly symmetry audit, and the prompt text.",
             path="methodology.html"),
        encoding="utf-8",
    )
    written.append("methodology.html")

    # ---- about.html ----
    (OUT / "about.html").write_text(
        page("OnScript · About", about_body(), depth=0,
             description=public_strings.ABOUT_DESCRIPTION, path="about.html"),
        encoding="utf-8",
    )
    written.append("about.html")

    # ---- posts.html (signed post archive) — always rendered so the URL is stable; linked in nav
    # only once HAS_POSTS. §Session-8.
    (OUT / "posts.html").write_text(
        page("OnScript · Posted threads", posts_log_body(_POSTED_THREADS), depth=0,
             description="The on-domain signed archive of every thread the composite accounts have posted.",
             path="posts.html"),
        encoding="utf-8",
    )
    written.append("posts.html")

    # ---- essays/ (S67-7a), written ONLY when essays exist ----
    # Reloaded here rather than trusted from import, so a test (and RUN C) sees the tree as it is
    # at render time. HAS_ESSAYS still gates the nav link, and the two agree because both read the
    # same directory.
    essays = load_essays()
    if essays:
        (OUT / "essays").mkdir(parents=True, exist_ok=True)
        # S72. The figure files, copied beside the pages that reference them. Deliberately NOT
        # appended to `written`: that list drives the sitemap, and a sitemap indexes pages. A file
        # that is named but absent logs and is skipped here and again at render, so the page ships.
        for essay in essays:
            for figure in essay_figures(essay):
                source = essay_figures_dir() / figure["name"]
                if not source.is_file():
                    print(f"[essay-figure] missing, not copied (skip-and-log): {source}", flush=True)
                    continue
                target = OUT / "essays" / "figures" / figure["name"]
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        (OUT / "essays" / "index.html").write_text(
            page("OnScript · Essays", essays_index_body(essays), depth=1,
                 description="Longer pieces about what the instrument measured, with receipts.",
                 path="essays/index.html"),
            encoding="utf-8",
        )
        written.append("essays/index.html")
        for essay in essays:
            slug = str(essay.get("slug"))
            (OUT / "essays" / f"{slug}.html").write_text(
                page(f"OnScript · {essay.get('title')}", essay_body(essay), depth=1,
                     description=str(essay.get("dek") or essay.get("title") or ""),
                     path=f"essays/{slug}.html"),
                encoding="utf-8",
            )
            written.append(f"essays/{slug}.html")

    # ---- structured corrections record ----
    (OUT / "corrections").mkdir(parents=True, exist_ok=True)
    (OUT / "corrections" / "index.html").write_text(
        page("OnScript · Corrections", corrections_index_body(CORRECTIONS), depth=1,
             description="Dated correction records, affected pages, resolutions, and reporting steps.",
             path="corrections/index.html"),
        encoding="utf-8",
    )
    written.append("corrections/index.html")
    for correction in CORRECTIONS:
        cid = correction["correction_id"]
        (OUT / "corrections" / f"{cid}.html").write_text(
            page(f"OnScript · Correction {cid}",
                 correction_permalink_body(correction, set(rendered_order)), depth=1,
                 description=f"Correction logged {correction.get('logged')} for {correction.get('day')}.",
                 path=f"corrections/{cid}.html"),
            encoding="utf-8",
        )
        written.append(f"corrections/{cid}.html")
    (OUT / "corrections" / "feed.xml").write_text(
        corrections_feed(CORRECTIONS), encoding="utf-8"
    )

    # ---- The Archive (dark feature 1.1, docs/11) — renders ONLY when FEATURES["archive"] is on
    # (build-dark, §0.2: a dark feature does not render publicly until its flag flips). §BUILD-PROGRAM 1.1.
    if config.feature_on("archive"):
        (OUT / "archive").mkdir(parents=True, exist_ok=True)
        chapters = _load_chapters()
        (OUT / "archive" / "index.html").write_text(
            page("OnScript · The Archive", archive_index_body(chapters), depth=1,
                 description="Twenty-five years of each party's language, distilled per era, with receipts.",
                 path="archive/index.html"),
            encoding="utf-8")
        written.append("archive/index.html")
        for ch in chapters:
            (OUT / "archive" / f"{ch['id']}.html").write_text(
                page(f"OnScript · {ch.get('label')} ({ch.get('party')})", chapter_page_body(ch), depth=1,
                     description=f"{ch.get('label')} — the {ch.get('party')} composite voice for this era, with receipts.",
                     path=f"archive/{ch['id']}.html"),
                encoding="utf-8")
            written.append(f"archive/{ch['id']}.html")

    # ---- 1.2 The absence map (dark) — renders ONLY when FEATURES["silence_board"] is on. Both
    # directions ship together (the release gate); the newest scored board is the landing page.
    if config.feature_on("silence_board"):
        (OUT / "silence").mkdir(parents=True, exist_ok=True)
        boards = sorted((DERIVED / "silence").glob("*.json")) if (DERIVED / "silence").exists() else []
        latest = None
        for f in boards:
            b = _load_json(f)
            if not b:
                continue
            (OUT / "silence" / f"{b.get('day')}.html").write_text(
                page(f"OnScript · The absence map ({b.get('day')})", silence_board_body(b), depth=1,
                     description=f"What the news was full of on {b.get('day')} that neither party would touch.",
                     path=f"silence/{b.get('day')}.html"),
                encoding="utf-8")
            written.append(f"silence/{b.get('day')}.html")
            latest = b
        (OUT / "silence" / "index.html").write_text(
            page("OnScript · The absence map",
                 silence_board_body(latest or {"scored": False, "gates": {"note": "No board has been built yet."}}),
                 depth=1, description="What the news is full of that neither party will touch — and the inverse.",
                 path="silence/index.html"),
            encoding="utf-8")
        written.append("silence/index.html")

    # ---- manifest-backed status and versioned machine exports ----
    manifest_inputs, assemble_history = status_exports.load_manifest_inputs(DERIVED / "manifest")
    status_model = status_exports.build_status(manifest_inputs, assemble_history, CORRECTIONS)
    degraded_days = status_exports.degraded_by_day(assemble_history)
    (OUT / "status").mkdir(parents=True, exist_ok=True)
    (OUT / "status" / "index.html").write_text(
        page("OnScript · Instrument status", status_body(status_model), depth=1,
             description="Manifest-backed operating status for the OnScript instrument.",
             path="status/index.html"),
        encoding="utf-8",
    )
    written.append("status/index.html")

    safe_top = dict(top)
    for key in ("by_peak", "by_velocity"):
        safe_top[key] = privacy.filter_rows(top.get(key) or [])[0]
    # The cycle fingerprint is the one assembly stamped on the latest published day,
    # so every export inherits the same identity as that day record (docs/36 Y1).
    cycle_fingerprint = days[-1][1].get("instrument_fingerprint") if days else None
    for relative, content in status_exports.static_exports(
            status_model, days, safe_top, cycle_fingerprint, degraded=degraded_days).items():
        target = OUT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    (OUT / "api").mkdir(parents=True, exist_ok=True)
    (OUT / "api" / "index.html").write_text(
        page("OnScript · Data and API", status_exports.api_documentation(), depth=1,
             description="JSON and CSV exports of OnScript days, phrases, corrections, and status.",
             path="api/index.html"),
        encoding="utf-8",
    )
    written.append("api/index.html")
    for relative, content in status_exports.experimental_exports(
            status_model, days, safe_top, CORRECTIONS, cycle_fingerprint,
            degraded=degraded_days).items():
        target = OUT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    watchlists = _load_json(config.REPO_ROOT / "pipeline" / "watchlists.json") or {}
    (OUT / "alerts").mkdir(parents=True, exist_ok=True)
    (OUT / "alerts" / "feed.xml").write_text(
        status_exports.watchlist_atom(
            days, watchlists.get("phrases") or [],
            alarm=(_load_json(DERIVED / "alarm" / "log.json") or {}, _load_json(alarm_page.RECORD_PATH))
            if config.feature_on("event_alarm") else None),
        encoding="utf-8"
    )

    # ---- static-host fallback ----
    (OUT / "404.html").write_text(
        page("OnScript · Page not found",
             '<h1>Page not found</h1><p>The requested page is not in this public record.</p>'
             '<p><a href="index.html">Return to OnScript</a></p>',
             depth=0, description="The requested OnScript page was not found.", path="404.html"),
        encoding="utf-8")
    written.append("404.html")

    # ---- unlisted working surfaces ----
    unlisted = annotation_packet_pages()

    # ---- machine-readable discovery surfaces (W2-B) ----
    # Feed entries are driven by the SAME `rendered` set as day pages and contain only deterministic
    # dates + aggregate counts. The sitemap is driven by `written`, so it cannot invent or omit a page.
    # `unlisted` is deliberately not in `written`: those pages are deployed and reachable but are
    # working surfaces, not part of the public record, so they are named here rather than omitted
    # quietly.
    (OUT / "feed.xml").write_text(atom_feed(rendered), encoding="utf-8")
    (OUT / "sitemap.xml").write_text(sitemap(written), encoding="utf-8")
    disallow = "".join(f"Disallow: /{path}\n" for path in sorted(unlisted))
    (OUT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n{disallow}Sitemap: {config.SITE_URL}/sitemap.xml\n",
        encoding="utf-8")

    return written


def main():
    office_gaps.refresh()
    written = build_site()
    print(f"OnScript site built -> {OUT}")
    print(f"Pages written: {len(written)}")
    # Summarize by section to keep the log readable.
    counts = {}
    for w in written:
        section = w.split("/")[0] if "/" in w else w
        counts[section] = counts.get(section, 0) + 1
    for section in sorted(counts):
        print(f"  {section}: {counts[section]}")


if __name__ == "__main__":
    main()
