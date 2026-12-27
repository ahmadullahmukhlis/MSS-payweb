import pytest
from pyweb.ai import RAG,VectorIndex
def test_status():
    index=VectorIndex(2)
    index.put("a",[1,0],"hello")
    rag=RAG(None,index)
    assert rag.reference_status(["a","b"])=={"a":True,"b":False}
    assert rag.require_references(["a"])==("a",)
    with pytest.raises(LookupError):rag.require_references(["b"])
    with pytest.raises(ValueError):rag.reference_status(["a","a"])
