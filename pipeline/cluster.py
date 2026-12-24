"""B2 — cluster extracted fragments into talking points, per party per day (§3, §4 B2).

Local, $0 (per R10): union-find over fragments that share a distinctive content trigram. A
cluster becomes a publishable talking point only if it spans >= 3 DISTINCT members (the
citation-integrity floor). Deterministic; independent of which generator produced the
fragments.
"""
from __future__ import annotations

from collections import Counter, defaultdict

from . import boilerplate, config, privacy


def _cluster_grams(text: str) -> set[str]:
    """Distinctive shared-phrase keys for clustering: content 4- and 5-grams. Longer than
    trigrams so fragments only merge on genuinely shared language, not common connectors like
    "the united states" (which chained distinct topics into one giant cluster)."""
    grams: set[str] = set()
    for toks in boilerplate.sentences(text):
        for n in (4, 5):
            for i in range(len(toks) - n + 1):
                g = " ".join(toks[i : i + n])
                if not boilerplate.is_low_content(g) and not boilerplate.is_boilerplate_ngram(g):
                    grams.add(g)
    return grams


class _UF:
    def __init__(self, n): self.p = list(range(n))
    def find(self, i):
        while self.p[i] != i:
            self.p[i] = self.p[self.p[i]]; i = self.p[i]
        return i
    def union(self, a, b): self.p[self.find(a)] = self.find(b)


def _unit(fragment: dict, statement: dict | None = None):
    statement = statement or {}
    return (statement.get("joint_group") or fragment.get("joint_group")
            or (statement.get("member") or {}).get("bioguide") or fragment.get("bioguide"))


def _admissible_support_phrase(gram: str) -> bool:
    """The three generation-time admission gates, applied before a support phrase can win."""
    return (not boilerplate.is_scaffold_key(gram)
            and not boilerplate.is_weak_label(gram)
            and not privacy.is_suppressed(gram))


def _folded(grams: set[str]) -> set[str]:
    return {boilerplate.fold_token(g) for g in grams}


def support_index(statements: list[dict]) -> dict[str, set[str]]:
    """{statement id: its folded cluster grams}: the full-text support universe for one party-day,
    tokenized once. cluster_day ranks every candidate phrase against it (audit 2026-12-22, job A)."""
    return {s["id"]: _folded(_cluster_grams(s.get("text", ""))) for s in statements if s.get("id")}


def support_for(gram: str, index: dict[str, set[str]]) -> set[str]:
    """The statements in `index` whose full text carries `gram` (apostrophe typography folded)."""
    folded = boilerplate.fold_token(gram)
    return {sid for sid, grams in index.items() if folded in grams}


def cluster_day(party: str, day: str, annotated_fragments: list[dict],
                statements_by_id: dict[str, dict] | None = None,
                day_statements: list[dict] | None = None) -> list[dict]:
    """Cluster fragments, then bind each component to one support phrase and one support set.

    ``source_text`` on an annotated fragment is used when a full statement map is not supplied. The
    production path supplies both, so phrase containment, carrier counts, quorum, and later citations
    all use the same statement-level ``contains_gram`` predicate.

    FULL-TEXT SUPPORT (audit 2026-12-22, job A). Fragments only DISCOVER a candidate phrase. Its
    support set is every statement in ``day_statements`` (the party's lane-1 statements for the day)
    whose full text carries the phrase. Before this, the support set was the statements that had a
    fragment in the component, and extract.py keeps at most five fragments per release, so every
    later use of a phrase in a long release went uncounted: on 2026-12-17 (D) and 2026-12-11 (R)
    every missed release was one at the five-fragment cap. ``member_count`` is the number of distinct
    OFFICES in the support set; units, releases and families are carried separately by the claim
    contract. Without ``day_statements`` (unit fixtures) the old fragment-bearing set is used.
    """
    frs = annotated_fragments
    if len(frs) < 3:
        return []
    grams = [_cluster_grams(f["text"]) for f in frs]
    index: dict[str, list[int]] = defaultdict(list)
    for i, gs in enumerate(grams):
        for g in gs:
            index[g].append(i)
    uf = _UF(len(frs))
    for members in index.values():
        for j in members[1:]:
            uf.union(members[0], j)

    clusters: dict[int, list[int]] = defaultdict(list)
    for i in range(len(frs)):
        clusters[uf.find(i)].append(i)

    # Full-text support universe, tokenized once per day (see docstring).
    day_units: dict[str, object] = {}
    day_offices: dict[str, object] = {}
    day_grams = support_index(day_statements or [])
    for s in day_statements or []:
        sid = s.get("id")
        if not sid:
            continue
        unit = _unit({}, s)
        if unit:
            day_units[sid] = unit
        office = (s.get("member") or {}).get("bioguide")
        if office:
            day_offices[sid] = office

    out: list[dict] = []
    for k, idxs in clusters.items():
        # A transitive component is only a candidate container. It is never itself the public
        # numerator. Components below quorum cannot contain a phrase at quorum, so they still die
        # here as the cheap first cut.
        component_units = {_unit(frs[i], (statements_by_id or {}).get(frs[i].get("statement")))
                           for i in idxs}
        component_units.discard(None)
        if len(component_units) < config.SYNC_MIN_MEMBERS:
            continue

        fragment_idxs_by_sid: dict[str, list[int]] = defaultdict(list)
        for i in idxs:
            sid = frs[i].get("statement")
            if sid:
                fragment_idxs_by_sid[sid].append(i)

        sid_to_fragment = {sid: frs[fragment_idxs[0]]
                           for sid, fragment_idxs in fragment_idxs_by_sid.items()}
        sid_to_unit: dict[str, object] = {}
        statement_grams: dict[str, set[str]] = {}
        for sid, first_fragment in sid_to_fragment.items():
            source = (statements_by_id or {}).get(sid)
            if source is None:
                source = {
                    "id": sid,
                    "text": first_fragment.get("source_text") or first_fragment.get("text", ""),
                    "joint_group": first_fragment.get("joint_group"),
                    "member": {"bioguide": first_fragment.get("bioguide")},
                }
            unit = _unit(first_fragment, source)
            if unit:
                sid_to_unit[sid] = unit
            statement_grams[sid] = _folded(_cluster_grams(source.get("text", "")))
        sid_to_office: dict[str, object] = {}
        for sid in statement_grams:
            source = (statements_by_id or {}).get(sid) or {}
            office = (source.get("member") or {}).get("bioguide") or sid_to_fragment[sid].get("bioguide")
            if office:
                sid_to_office[sid] = office
        if day_statements is not None:
            # Production: count from the full text of every statement of the party-day.
            statement_grams = day_grams
            sid_to_unit = {**sid_to_unit, **day_units}
            sid_to_office = {**sid_to_office, **day_offices}

        candidates = sorted({g for i in idxs for g in grams[i]})
        ranked: list[tuple[int, int, int, str, set, set]] = []
        raw_ranked: list[tuple[int, int, int, str, set, set]] = []
        for gram in candidates:
            support_statements = support_for(gram, statement_grams)
            support_units = {sid_to_unit[sid] for sid in support_statements if sid in sid_to_unit}
            row = (len(support_units), len(support_statements), len(gram.split()), gram,
                   support_units, support_statements)
            raw_ranked.append(row)
            if _admissible_support_phrase(gram):
                ranked.append(row)

        # Prefer the admissible phrase carried by the most distinct units, then the number of source
        # statements carrying it, the longer phrase, and lexicographic order. Each statement was
        # tokenized once above; candidate ranking is now set membership rather than repeated scans of
        # full statement bodies. If every candidate fails admission, retain the best raw phrase so the
        # existing assembly gate can reject and log its specific reason. Nothing from that fallback
        # reaches a public surface.
        pool = ranked or raw_ranked
        if not pool:
            continue
        carrier_count, _carriers, _words, label, _support_units, support_statements = sorted(
            pool, key=lambda row: (-row[0], -row[1], -row[2], row[3])
        )[0]

        support_idxs = [i for i in idxs if frs[i].get("statement") in support_statements]
        topics = Counter(t for i in support_idxs for t in frs[i].get("topics", []))

        # Keep one representative per support unit. A fragment that visibly carries P wins within
        # its unit; length and text make the remaining choice deterministic. A support statement can
        # carry P outside the extracted fragment, so the fallback remains for verbatim audit only.
        unit_fragments: dict[object, list[int]] = defaultdict(list)
        for sid in support_statements:
            unit = sid_to_unit.get(sid)
            if not unit or not fragment_idxs_by_sid.get(sid):
                continue   # counted, but no extracted fragment to show as a receipt quote
            unit_fragments[unit].extend(fragment_idxs_by_sid[sid])
        frags: list[dict] = []
        for unit in sorted(unit_fragments, key=str):
            i = sorted(
                unit_fragments[unit],
                key=lambda n: (label not in grams[n],
                               len((frs[n].get("text") or "").split()),
                               frs[n].get("text") or "", frs[n].get("statement") or ""),
            )[0]
            frags.append({"text": frs[i]["text"], "statement": frs[i]["statement"]})
        out.append({
            "id": f"{day}-{party}-{len(out):02d}",
            "party": party, "day": day, "label": label,
            # The printed "N of us": distinct offices carrying the phrase (audit 2026-12-22, job A).
            # carrier_count (joint-aware units) ranks candidates and keeps its own quorum in verify.
            "member_count": len({sid_to_office[sid] for sid in support_statements
                                 if sid in sid_to_office}),
            "statements": sorted(support_statements),
            "fragments": frags,
            "topics": [t for t, _ in topics.most_common(3)],
            "leadership_first": False,
        })
    out.sort(key=lambda tp: tp["member_count"], reverse=True)
    # re-id after sort so ids are stable by rank
    for rank, tp in enumerate(out):
        tp["id"] = f"{day}-{party}-{rank:02d}"
    return out
