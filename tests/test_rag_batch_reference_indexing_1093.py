from unittest.mock import Mock
import pytest
from pyweb.ai import RAG,VectorIndex

def test_batch_references_preflight_and_atomic_publish():
    provider=Mock()
    index=VectorIndex(2)
    rag=RAG(provider,index)
    with pytest.raises(ValueError):rag.add_many([("a","first"),("a","duplicate")])
    provider.embed.assert_not_called()
    provider.embed.side_effect=[[1,0],RuntimeError("provider failed")]
    with pytest.raises(RuntimeError):rag.add_many([("a","first"),("b","second")])
    assert index.count()==0
    provider.embed.side_effect=[[1,0],[0,1]]
    assert rag.add_many([("a","first"),("b","second")])==2
    assert index.count()==2
