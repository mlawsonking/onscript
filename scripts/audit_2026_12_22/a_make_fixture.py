# Audit 2026-12-22 job A. AUDIT_A_STATE = folder holding statements.jsonl.gz, extractions.jsonl and
# ledger.json from an extracted data-latest state.tar.gz. See docs/audit-2026-12-22/HANDOFF-A.md.
"""Build tests/fixtures/audit_a_real_days.json from the 2026-12-21 data-latest release extract.

usage: python make_fixture.py REPO OUT_JSON
Statement text is NOT copied. Each statement keeps its identity fields and a `text` made only of the
exact surface spans where it carries the phrase (as published, apostrophes and case intact), joined by
". " so each span is its own sentence. Extraction fragments are copied only where they carry the label
and contain no redaction label. Any statement whose spans touch a redaction label is dropped and
counted. Ledger rows carry bioguide ids and family ids only.
"""
import os, gzip, json, sys, re, os
sys.path.insert(0, sys.argv[1])
from pipeline import boilerplate, contracts  # noqa: E402

REPO, OUT = sys.argv[1], sys.argv[2]
STATE = os.environ["AUDIT_A_STATE"]
LABEL_RE = re.compile(r"<private-individual(?:-[0-9A-Za-z]+)?>")
stmts = [json.loads(l) for l in gzip.open(f"{STATE}/statements.jsonl.gz", "rt", encoding="utf-8")]
ext = {}
for l in open(f"{STATE}/extractions.jsonl", encoding="utf-8"):
    r = json.loads(l); ext[r["id"]] = r.get("fragments") or []

def cutoff(day):
    return json.load(open(f"{REPO}/data/derived/manifest/assemble-{day}.json"))["generated_at"]

dropped = 0
def slim(s, label, with_fragments):
    global dropped
    occ = contracts.phrase_occurrences(s, label, "fixture")
    spans = [o["surface_text"] for o in occ]
    if not spans or any(LABEL_RE.search(x) for x in spans):
        dropped += 1
        return None
    m = s.get("member") or {}
    row = {"id": s["id"], "published_at": s["published_at"], "observed_at": s.get("observed_at"),
           "lane": s.get("lane"), "syndicated": bool(s.get("syndicated")), "url": s.get("url"),
           "member": {"bioguide": m.get("bioguide"), "party": m.get("party"), "state": m.get("state"),
                      "name": m.get("name")},
           "joint_group": s.get("joint_group"),
           "document_family": {"family_id": (s.get("document_family") or {}).get("family_id")},
           "text": ". ".join(spans) + "."}
    if with_fragments:
        row["fragments"] = [f["text"] for f in ext.get(s["id"], [])
                            if boilerplate.contains_gram(f["text"], label) and not LABEL_RE.search(f["text"])]
        row["fragments_at_cap"] = len(ext.get(s["id"], [])) >= 5
        # The fragments are verbatim windows of the source; keeping them as sentences of the reduced
        # text keeps them verbatim here too, which the verifier checks.
        parts = list(dict.fromkeys(row["fragments"] + spans))
        row["text"] = ". ".join(parts) + "."
    return row

def claims(day, party, label, with_fragments=False):
    carry = [s for s in stmts if s["published_at"] == day and s.get("lane") == 1
             and (s.get("member") or {}).get("party") == party
             and boilerplate.contains_gram(s.get("text", ""), label)]
    rows = [r for r in (slim(s, label, with_fragments) for s in carry) if r]
    return {"day": day, "party": party, "label": label, "assemble_generated_at": cutoff(day),
            "party_day_statements": sum(1 for s in stmts if s["published_at"] == day and s.get("lane") == 1
                                        and (s.get("member") or {}).get("party") == party),
            "statements": sorted(rows, key=lambda r: r["id"])}

ledger = json.load(open(f"{STATE}/ledger.json", encoding="utf-8"))
def phrase(ngram):
    e = ledger[ngram]
    from pipeline.phrase_window import public_phrase_window
    from pipeline import build
    w = public_phrase_window(build.phrase_page(ngram, e))
    peak = w["peak_day"]
    carry = [s for s in stmts if s["published_at"] == peak and s.get("lane") == 1
             and boilerplate.contains_gram(s.get("text", ""), ngram)]
    return {"ngram": ngram, "ledger_entry": e, "peak_day": peak,
            "peak_day_statements": sorted([r for r in (slim(s, ngram, False) for s in carry) if r],
                                          key=lambda r: r["id"])}

late = json.load(open(os.environ["AUDIT_A_FIRST_SEEN_JSON"]))["old_late"]
LATE_SLUG = next(sl for sl in sorted(late)
                 if json.load(open(f"{REPO}/data/derived/phrases/{sl}.json", encoding="utf-8"))["ngram"] in ledger
                 and len(ledger[json.load(open(f"{REPO}/data/derived/phrases/{sl}.json", encoding="utf-8"))["ngram"]]["daily"]) < 60)
fixture = {
    "_about": ("Audit 2026-12-22 job A. Built by scratch make_fixture.py from the public 2026-12-21 "
               "data-latest release (privacy-redacted view). Statement text is replaced by the exact "
               "surface spans that carry the phrase; no other source text is kept."),
    "claims": {
        "2026-12-17-D": claims("2026-12-17", "D", "to the president’s desk", True),
        "2026-12-11-R": claims("2026-12-11", "R", "the house of representatives", True),
        "2026-07-27-D": claims("2026-07-27", "D", "ron wyden and jeff merkley", True),
        "2026-10-15-D": claims("2026-10-15", "D", "we write to express", True),
        "2026-11-20-D": claims("2026-11-20", "D", "in the house of representatives", True),
    },
    "phrases": {
        "00362dc106d4310f": phrase(json.load(open(f"{REPO}/data/derived/phrases/00362dc106d4310f.json", encoding="utf-8"))["ngram"]),
        LATE_SLUG: phrase(json.load(open(f"{REPO}/data/derived/phrases/{LATE_SLUG}.json", encoding="utf-8"))["ngram"]),
    },
}
json.dump(fixture, open(OUT, "w", encoding="utf-8", newline="\n"), indent=1, ensure_ascii=False, sort_keys=True)
print("dropped statements touching a redaction label:", dropped)
for k, v in fixture["claims"].items():
    print(k, len(v["statements"]), "carrying statements")
for k, v in fixture["phrases"].items():
    print(k, v["ngram"], v["peak_day"], len(v["peak_day_statements"]), "first_seen", v["ledger_entry"]["first_seen"]["date"])
print("bytes", os.path.getsize(OUT))
