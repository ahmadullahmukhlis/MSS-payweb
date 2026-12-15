from unittest.mock import Mock
from pyweb.ai import RAG,VectorIndex

def test_reference_inventory_avoids_provider_calls():
    provider=Mock()
    index=VectorIndex(2)
    index.put("one",[1,0],"first")
    rag=RAG(provider,index)
    assert rag.count()==1
    assert rag.contains("one")
    assert not rag.contains("two")
    provider.embed.assert_not_called()
    provider.complete.assert_not_called()
