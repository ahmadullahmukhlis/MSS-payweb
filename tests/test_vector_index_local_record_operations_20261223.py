
import pytest
from pyweb.ai import VectorIndex

def test_local_record_operations():
    index=VectorIndex(2)
    index.put_many([("a",[1,0],"one"),("b",[0,1],"two")])
    assert index.local_record("a")=={"id":"a","vector":[1,0],"text":"one"}
    assert index.local_records(["a","missing"])["missing"] is None
    assert index.local_keys(limit=1)==("a",)
    assert index.local_replace_text("b","new")
    assert index.local_replace_vector("b",[1,0])
    assert index.cosine_similarity([1,0],[1,0])==pytest.approx(1)
    assert index.local_search_selected([1,0],["b","missing"])[0]["text"]=="new"
    assert index.local_search_record("a")[0]["id"]=="b"
    clone=index.local_clone()
    assert clone.local_remove_many(["a","b"])==2
    assert index.count()==2
    row=index.local_record("a")
    row["vector"][0]=0
    assert index.local_record("a")["vector"]==[1,0]
