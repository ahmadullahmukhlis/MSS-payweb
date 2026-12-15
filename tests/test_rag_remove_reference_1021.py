from unittest.mock import Mock
from pyweb.ai import RAG,VectorIndex

def test_removed_reference_is_not_sent_to_provider():
    provider=Mock()
    provider.embed.return_value=[1,0]
    provider.complete.return_value="answer"
    rag=RAG(provider,VectorIndex(2))
    rag.add("old","obsolete reference")
    assert rag.remove("old")
    assert not rag.remove("old")
    assert provider.embed.call_count==1
    assert rag.answer("question")["sources"]==[]
    assert "obsolete reference" not in str(provider.complete.call_args)
