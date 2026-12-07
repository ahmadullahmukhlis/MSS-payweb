import pytest
from pyweb.retrieval_workflows import Retrieval

class Index:
    def search(self, vector, limit=5):
        return [{"id":"a","text":"alpha","score":0.9},{"id":"b","text":"beta","score":0.3}][:limit]

def test_search():
    service=Retrieval(Index(), lambda q:[1])
    assert [h["id"] for h in service.search("query",minimum=.5)] == ["a"]
    assert len(service.search("query",limit=1)) == 1

@pytest.mark.parametrize("query,kwargs",[("",{}),("x",{"limit":0}),("x",{"minimum":float("nan")})])
def test_invalid(query,kwargs):
    with pytest.raises(ValueError):
        Retrieval(Index(),lambda q:[1]).search(query,**kwargs)

def test_fusion():
    service=Retrieval(Index(),lambda q:[1])
    assert service.hybrid(["x","x"]) == service.hybrid(["x"])
    assert service.hybrid(["x","y"],limit=1)[0]["id"] == "a"

def test_context():
    service=Retrieval(Index(),lambda q:[1])
    result=service.context(service.search("x"),max_chars=7)
    assert result == {"context":"[1] alp","citations":["a"]}
