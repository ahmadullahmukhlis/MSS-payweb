import pytest
from pyweb.ai import VectorIndex

def test_deterministic_exclusion():
    index=VectorIndex(2)
    for key in ("z","b","a"): index.put(key,[1,0],key)
    index.put("low",[0,1],"low")
    assert [x["id"] for x in index.search([1,0],2)]==["a","b"]
    assert [x["id"] for x in index.local_search_excluding([1,0],["a"],limit=2,min_score=.9)]==["b","z"]
    with pytest.raises(ValueError): index.local_search_excluding([1,0],["a","a"])
    with pytest.raises(ValueError): index.local_search_excluding([1,0],[],limit=True)
