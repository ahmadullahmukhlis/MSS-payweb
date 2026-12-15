import pytest
from pyweb.ai import VectorIndex

def test_local_vector_inspection():
    index=VectorIndex(2)
    assert index.count()==0
    index.put("item",[1,0],"text")
    assert index.count()==1 and index.contains("item")
    assert not index.contains("missing")
    index.remove("item")
    assert index.count()==0
    with pytest.raises(ValueError):index.contains("")
