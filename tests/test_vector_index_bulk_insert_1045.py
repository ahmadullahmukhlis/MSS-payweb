import pytest
from pyweb.ai import VectorIndex

def test_batch_insertion_validates_before_mutation():
    index=VectorIndex(2)
    index.put("original",[1,0],"old")
    with pytest.raises(ValueError):
        index.put_many([("original",[0,1],"new"),("bad",[0,0],"bad")])
    assert index.search([1,0])[0]["text"]=="old"
    assert index.put_many([("b",[0,1],"B"),("c",[1,1],"C")])==2
    assert len(index.items)==3
