
import pytest
from pyweb.ai_retrieval_rank_fusion import fuse_rankings
def ids(rows,**kw): return [r["id"] for r in fuse_rankings(rows,**kw)]
def test_weighted_priority():
    assert ids([["a"],["b"]],weights=[1,2])==["b","a"]
def test_zero_source():
    assert ids([["a"],["b"]],weights=[0,1])==["b"]
def test_weight_generator():
    assert ids([["a"]],weights=iter([1]))==["a"]
def test_exact_weighted_score():
    assert fuse_rankings([["a"]],constant=1,weights=[3])[0]["score"]==1.5
@pytest.mark.parametrize("weights", [[1,2],[0],[-1],[1001],[True],"1"])
def test_invalid_weights(weights):
    with pytest.raises(ValueError): fuse_rankings([["a"]],weights=weights)
