"""The family assignment looks up above-threshold neighbours instead of scanning every cluster.

`_families_from_retrieval` used to compare each document against the anchor of every cluster
built so far, which grows with the square of the corpus. It now reads the above-threshold pairs
of `exact` directly. These tests pin that the two give the same clusters, using the scan (kept
here as the reference) on a corpus built to contain chains: A near B, B near C, A not near C,
which is where an anchor rule and a transitive rule would differ.
"""
from __future__ import annotations

import random

from pipeline import config, document_families


def _corpus(seed: int, groups: int = 60) -> list[dict]:
    rng = random.Random(seed)
    vocabulary = [f"w{index}" for index in range(4000)]
    documents = []
    for group in range(groups):
        base = [rng.choice(vocabulary) for _ in range(90)]
        current = list(base)
        for variant in range(rng.randint(1, 7)):
            # Each variant drifts a little further from the last one, so the early and late
            # members of a group can fall on opposite sides of the threshold.
            current = list(current)
            for _ in range(rng.randint(0, 4)):
                current[rng.randrange(len(current))] = rng.choice(vocabulary)
            documents.append({
                "id": f"s{group:03d}-{variant}-{rng.randrange(10**6):06d}",
                "text": " ".join(current),
                "published_at": "2026-07-24",
                "member": {"bioguide": f"M{rng.randrange(40):03d}", "party": "D"},
                "joint_group": None,
            })
    return documents


def _scan_clusters(usable, exact) -> list[list[int]]:
    """The assignment as it was before the lookup: every cluster's anchor is compared."""
    clusters: list[dict] = []
    for index in range(len(usable)):
        choices = []
        for cluster_index, cluster in enumerate(clusters):
            anchor = cluster["medoid_index"]
            similarity = exact.get((min(index, anchor), max(index, anchor)), 0.0)
            if similarity >= config.DOCUMENT_FAMILY_JACCARD:
                choices.append((similarity, cluster_index))
        if choices:
            _similarity, chosen = max(choices, key=lambda item: (item[0], -item[1]))
            clusters[chosen]["indexes"].append(index)
        else:
            clusters.append({"medoid_index": index, "indexes": [index]})
    return [cluster["indexes"] for cluster in clusters]


def _expected_families(usable, exact) -> list[list[str]]:
    expected = []
    for indexes in _scan_clusters(usable, exact):
        members = [usable[index][0] for index in indexes]
        offices = {row["member"]["bioguide"] for row in members}
        if len(members) >= 2 and len(offices) >= 2:
            expected.append([row["id"] for row in members])
    return expected


def test_the_lookup_assigns_the_same_clusters_as_the_scan():
    compared = 0
    for seed in (1, 2, 3, 4, 5):
        usable, exact = document_families._retrieval(_corpus(seed))
        families = document_families._families_from_retrieval(usable, exact)
        assert [family["statement_ids"] for family in families] == _expected_families(usable, exact)
        compared += len(families)
    # The fixture must exercise the rule, not pass on an empty comparison.
    assert compared >= 50


def test_the_fixture_contains_pairs_on_both_sides_of_the_threshold():
    usable, exact = document_families._retrieval(_corpus(1))
    above = sum(1 for value in exact.values() if value >= config.DOCUMENT_FAMILY_JACCARD)
    below = sum(1 for value in exact.values() if value < config.DOCUMENT_FAMILY_JACCARD)
    assert above >= 20 and below >= 20

