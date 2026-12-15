import pytest
from pyweb.ai import VectorIndex

def test_similarity_threshold():
    index=VectorIndex(2)
    index.put("same",[1,0],"a")
    index.put("orthogonal",[0,1],"b")
    index.put("opposite",[-1,0],"c")
    assert [x["id"] for x in index.search([1,0],min_score=.5)]==["same"]
    assert len(index.search([1,0],min_score=0))==2
    assert len(index.search([1,0]))==3
    for bad in (True,2,float("nan")):
        with pytest.raises(ValueError):index.search([1,0],min_score=bad)
