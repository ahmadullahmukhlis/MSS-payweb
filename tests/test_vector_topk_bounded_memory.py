from pyweb.ai import VectorIndex

def test_top_k_and_stable_ties():
    index=VectorIndex(2)
    index.put("a",[1,0],"first")
    index.put("b",[1,0],"second")
    index.put("c",[0,1],"third")
    assert [item["id"] for item in index.search([1,0],limit=2)]==["a","b"]
    assert len(index.search([1,0],limit=10))==3
