import pytest
from pyweb.ai import VectorIndex

@pytest.mark.parametrize("items",[[("x"*181,[1,0],"ok")],[(" ",[1,0],"ok")],[("x",[1,0],"é"*32769)],[(str(i),[1,0],"x"*65536) for i in range(17)]])
def test_batch_validation(items):
    index=VectorIndex(2)
    with pytest.raises(ValueError): index.put_many(items)
    assert index.count()==0

def test_dimension_budget():
    index=VectorIndex(65536)
    with pytest.raises(ValueError,match="dimension budget"): index.put_many([None]*31)

def test_valid_batch():
    index=VectorIndex(2)
    assert index.put_many([("a",[1,0],"ok")])==1
