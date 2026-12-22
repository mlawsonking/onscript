"""Shared code for the close-reading kit. Standard library only."""
import hashlib, json, re, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = (HERE / "RULES.md").read_text(encoding="utf-8")
QDOC = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
VERSION = QDOC["rules_version"]
QUESTIONS = {q["id"]: q for q in QDOC["questions"]}
POS = ("supports", "opposes", "mixed", "unclear")
BASES = ("argued", "acted", "listed")
CALLS = ("clear", "close")
KINDS = ("position", "announcement", "ceremonial", "other")
TOPICS = ("immigration economy_inflation healthcare abortion guns crime education energy_climate israel_gaza "
          "ukraine_russia china tech_ai veterans agriculture housing taxes_debt labor elections_democracy courts "
          "infrastructure social_security_medicare disasters trade_tariffs district_funding other").split()
MAX_CHARS = 9000


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def prompt_text():
    """The whole reader instrument: rules, topics and questions. Its hash is the rules identity."""
    lines = [RULES.strip(), "", "## Topic list", ", ".join(TOPICS), "", "## Policy questions", ""]
    for q in QUESTIONS.values():
        lines.append(f"- **{q['id']}**: {q['q']}. Counts: {q['in']} Doesn't count: {q['out']}")
    return "\n".join(lines) + "\n"


def rules_sha():
    return sha(prompt_text())


_TAG = re.compile(r"\(\s*(?:[RDI]|Rep|Dem|Ind)\.?\s*[-–—,]\s*[A-Z][A-Za-z.]{1,6}(?:\s*[-–]\s*(?:\d+|AL|At[- ]Large))?\s*\)")
_WS = re.compile(r"[ \t\u00a0]+")


def mask(text, name):
    """Hide who released the statement: the author's own name and every (R-TX) style tag."""
    text = _TAG.sub("", text or "")
    parts = [p for p in re.split(r"\s+", (name or "").strip()) if p]
    parts = [p.strip(",") for p in parts if p.strip(".,").lower() not in ("jr", "sr", "ii", "iii", "iv", "dr")]
    text = re.sub(r"\S+@\S+\.\w+|(?<!\w)@\w+", "[CONTACT]", text)
    if len(parts) >= 2:
        full = re.compile(r"\b" + re.escape(parts[0]) + r"(?:\s+[A-Z][\w.'’\"“”-]*){0,2}\s+"
                          + re.escape(parts[-1]) + r"\b", re.I)
        text = full.sub("[MEMBER]", text)
        text = re.sub(r"\b" + re.escape(parts[-1]) + r"(?=\b|['’]s)", "[MEMBER]", text,
                      flags=0)
        text = re.sub(r"\b" + re.escape(parts[-1].upper()) + r"\b", "[MEMBER]", text)
    return text


def tidy(text):
    text = unicodedata.normalize("NFC", text or "")
    text = re.sub(r"https?://\S+", "", text)
    text = _WS.sub(" ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()


_Q = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-", "\u00a0": " "})


def fold(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text or "").translate(_Q)).strip().lower()


def quote_ok(quote, shown):
    """A label survives only if its words are really in what the reader was shown."""
    q = fold(quote).strip(' ".')
    n = len(q.split())
    return 4 <= n <= 60 and q in fold(shown)


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def write_jsonl(path, rows):
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    tmp.replace(path)
