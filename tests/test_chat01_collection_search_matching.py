import pytest
from pyweb.scout_collection_engine import CollectionEngine
def test_matching():
    e=CollectionEngine("x",fields=["id","text"],searchable=["text"])
    rev=e.index_documents([{"id":"a","text":"red blue"},{"id":"b","text":"blue red"},{"id":"c","text":"red"}])
    assert {r["id"] for r in e.search("red blue",match="any")}=={"a","b","c"}
    assert [r["id"] for r in e.search("red blue",match="phrase",revision=rev)]==["a"]
    e.delete("c")
    with pytest.raises(RuntimeError):e.search("red",revision=rev)
    with pytest.raises(ValueError):e.search("red",match="bad")
