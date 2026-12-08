from pyweb.services import Cache
from pyweb.cache_explicit_negative_lookup import NegativeLookup
def test_negative():
    lookup=NegativeLookup(Cache())
    calls=[]
    def load():calls.append(1)
    assert lookup.lookup("missing",load) is None
    assert lookup.lookup("missing",load) is None
    assert calls==[1]
    lookup.invalidate("missing")
    assert lookup.lookup("missing",lambda:42)==42
