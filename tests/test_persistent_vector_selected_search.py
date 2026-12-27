import pytest
from pyweb.agents import PersistentVectorIndex

def test_selected_search(monkeypatch):
    index=PersistentVectorIndex(None,"docs",2)
    monkeypatch.setattr(index,"records",lambda keys:{"b":{"vector":[1,0],"text":"B"},"a":{"vector":[1,0],"text":"A"},"c":{"vector":[0,1],"text":"C"},"missing":None})
    assert [r["id"] for r in index.search_selected([1,0],["a","b","c","missing"],min_score=.9)]==["a","b"]
    assert len(index.search_selected([1,0],["a"],limit=1))==1
    with pytest.raises(ValueError): index.search_selected([1,0],[],limit=True)
    with pytest.raises(ValueError): index.search_selected([1,0],[],min_score=2)
