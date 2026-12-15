import pytest
from pyweb.ai import RAG,VectorIndex
from pyweb.ai_testing import FakeProvider
def test_rag_can_be_verified_without_network():
    provider=FakeProvider(completions=["answer"],embeddings=[[1,0],[1,0]])
    rag=RAG(provider,VectorIndex(2))
    rag.add("one","reference")
    result=rag.answer("question")
    assert result["answer"]=="answer" and result["sources"][0]["id"]=="one"
    assert provider.embedding_calls==["reference","question"]
    assert "reference" in provider.completion_calls[0][-1]["content"]
    provider.assert_consumed()
    with pytest.raises(AssertionError):provider.complete([])
def test_recorded_calls_and_errors_are_explicit():
    fake=FakeProvider(completions=[RuntimeError("provider down"),"ok"])
    messages=[{"role":"user","content":"hello"}]
    with pytest.raises(RuntimeError):fake.complete(messages)
    with pytest.raises(AssertionError):fake.assert_consumed()
    messages[0]["content"]="changed"
    fake.assert_completion(0,[{"role":"user","content":"hello"}])
    assert fake.complete(messages)=="ok"
    fake.assert_consumed()
