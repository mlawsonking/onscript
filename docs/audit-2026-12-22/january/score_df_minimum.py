"""Score candidate minimums on the replays. usage: score_df_minimum.py <folder of replay pickles>

A phrase is wrongly deleted on a day when the share test removes it although its share over the whole
Congress is under the cap (it is in that Congress's finished ledger)."""
import pickle, sys
D = {N: pickle.load(open(f"{sys.argv[1]}/{N}.pkl", "rb")) for N in (116, 117, 118, 119)}
for congress_min, group_min in ((0, 40), (0, 200), (0, 1000), (0, 5000), (5000, 200), (10000, 40), (10000, 200),
                                (10000, 400), (15000, 200)):
    total, rows = 0, []
    for N, d in D.items():
        final, wrong, phrase_days, start = d["final"], {}, 0, None
        for day, docs, over in d["snaps"]:
            if sum(docs.values()) < congress_min or not any(n >= group_min for n in docs.values()):
                continue
            start = start or day[5:]
            bad = {g for g, l in over.items() if any(n >= group_min for _, _, n in l)} & final
            phrase_days += len(bad)
            for g in bad:
                wrong[g] = wrong.get(g, 0) + 1
        total += phrase_days
        rows.append((N, start or "after Mar 31", len(wrong), phrase_days, sorted(wrong, key=lambda g: -wrong[g])[:5]))
    print(f"Congress {congress_min}, group {group_min}: {total} wrong phrase-days", *rows, sep="\n   ")
