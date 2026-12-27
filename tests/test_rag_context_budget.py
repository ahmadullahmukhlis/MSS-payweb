import json
import pytest
from pyweb.ai import RAG, VectorIndex


class Provider:
    def __init__(self):
        self.calls = []

    def embed(self, text):
        return [1, 0]

    def complete(self, messages):
        self.calls.append(messages)
        return "grounded"


def test_bounded_rag_skips_large_sources_and_preserves_unicode():
    provider = Provider()
    index = VectorIndex(2)
    index.put("large", [1, 0], "x" * 500)
    index.put("small", [0.9, 0.1], "سلام")
    result = RAG(provider, index).answer_bounded("question", context_bytes=80)
    assert [hit["id"] for hit in result["sources"]] == ["small"]
    payload = provider.calls[0][1]["content"].split("References (JSON data):\n", 1)[1]
    assert len(payload.encode("utf-8")) <= 80
    assert json.loads(payload) == [{"id": "small", "text": "سلام"}]


def test_bounded_rag_does_not_generate_without_evidence():
    provider = Provider()
    index = VectorIndex(2)
    index.put("large", [1, 0], "x" * 500)
    assert RAG(provider, index).answer_bounded("question", context_bytes=10) == {
        "answer": None, "sources": []
    }
    assert provider.calls == []


@pytest.mark.parametrize("options", [{"context_bytes": 0}, {"limit": True}, {"min_score": 2}])
def test_bounded_rag_rejects_invalid_options(options):
    with pytest.raises(ValueError):
        RAG(Provider(), VectorIndex(2)).answer_bounded("question", **options)
