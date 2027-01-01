"""Test helper: treat the given phrases as checked against the older releases and found in none of them.

A first office may be named only for such a phrase (pipeline/earlier_use.py), so a test about how the first
office is worded has to say that the check was made."""
from pipeline import build, earlier_use


class checked_none:
    def __init__(self, *ngrams):
        self.table = {"phrases": {build.phrase_slug(ngram): [0] for ngram in ngrams}}

    def __enter__(self):
        self.saved = earlier_use._CACHE.get(str(earlier_use.PATH))
        earlier_use._CACHE[str(earlier_use.PATH)] = self.table

    def __exit__(self, *exc):
        earlier_use._CACHE.pop(str(earlier_use.PATH), None)
        if self.saved is not None:
            earlier_use._CACHE[str(earlier_use.PATH)] = self.saved
