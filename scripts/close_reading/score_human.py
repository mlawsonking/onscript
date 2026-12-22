"""Compare a person's blind answers with the labels. usage: score_human.py KEY.json ANSWERS.json (a list of {"i":1,"a":"supports"})"""
import collections, json, sys
key = {k["i"]: k for k in json.load(open(sys.argv[1], encoding="utf-8"))["items"]}
ans = {int(a["i"]): a["a"] for a in json.load(open(sys.argv[2], encoding="utf-8"))}
wrong = [(i, k["q"], k["party"], "label " + k["label"], "person " + ans[i]) for i, k in key.items() if i in ans and ans[i] != k["label"]]
by = collections.Counter((key[i]["party"], ans[i] == key[i]["label"]) for i in ans if i in key)
print(json.dumps({"label": "author-annotated, single human rater, provisional", "answered": len(ans), "agree": len(ans) - len(wrong), "of": len(key),
                  "pass": len(ans) == len(key) and len(ans) - len(wrong) >= 54, "agree_by_party": {p: [by[p, True], by[p, True] + by[p, False]] for p in "DR"}, "differences": wrong}, indent=1))
