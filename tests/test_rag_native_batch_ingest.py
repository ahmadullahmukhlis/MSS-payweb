import pytest
from pyweb.ai import RAG,VectorIndex
def test_batch():
    class P:
        def embed_many(self,texts):return [[1,0] for t in texts]
    index=VectorIndex(2)
    rag=RAG(P(),index)
    assert rag.add_embedded_batch([("a","hello"),("b","world")])==2
    with pytest.raises(ValueError):rag.add_embedded_batch([("a","x"),("a","y")])
    assert index.count()==2
