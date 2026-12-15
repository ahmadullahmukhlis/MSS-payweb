from unittest.mock import Mock
from pyweb.ai import RAG,VectorIndex

def test_rag_similarity_threshold_excludes_irrelevant_sources():
    provider=Mock()
    provider.embed.return_value=[1,0]
    provider.complete.return_value="answer"
    index=VectorIndex(2)
    index.put("relevant",[1,0],"keep this")
    index.put("irrelevant",[0,1],"exclude this")
    result=RAG(provider,index).answer("question",min_score=.5)
    assert [item["id"] for item in result["sources"]]==["relevant"]
    assert "exclude this" not in str(provider.complete.call_args)
