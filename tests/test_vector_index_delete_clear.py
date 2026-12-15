from pyweb.ai import VectorIndex

def test_delete_and_clear_change_search_results():
    index=VectorIndex(2)
    index.put("a",[1,0],"alpha")
    index.put("b",[0,1],"beta")
    assert index.remove("a") is True
    assert index.remove("a") is False
    assert [row["id"] for row in index.search([1,0])]==["b"]
    assert index.clear()==1
    assert index.search([1,0])==[]
    assert index.clear()==0
