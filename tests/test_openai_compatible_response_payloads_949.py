from unittest.mock import Mock
import pytest
from pyweb.ai import OpenAICompatible

def provider(result):
    p=object.__new__(OpenAICompatible);p.model="chat";p.embedding_model="embed"
    p._post=Mock(return_value=result)
    return p

@pytest.mark.parametrize("payload",[{},{"choices":[]},{"choices":[{"message":{"content":None}}]}])
def test_invalid_completion(payload):
    p=provider(payload)
    messages=[{"role":"user","content":"hello"}]
    with pytest.raises(ValueError,match="Invalid completion response"):
        p.complete(messages)
    p._post.assert_called_once_with("/chat/completions",{"model":"chat","messages":messages})

@pytest.mark.parametrize("vector",[[],[True],[float("inf")],["1"],[10**1000]])
def test_invalid_embedding(vector):
    with pytest.raises(ValueError,match="Invalid embedding response"):
        provider({"data":[{"embedding":vector}]}).embed("hello")

def test_valid_responses():
    p=provider({"choices":[{"message":{"content":"ok"}}]})
    messages=[{"role":"user","content":"hello"}]
    assert p.complete(messages)=="ok"
    p._post.assert_called_once_with("/chat/completions",{"model":"chat","messages":messages})
    assert provider({"data":[{"embedding":[1,.5]}]}).embed("hello")==[1,.5]


def test_empty_completion_rejected_before_transport():
    p=provider({"choices":[{"message":{"content":"ok"}}]})
    with pytest.raises(ValueError,match="Invalid completion message count"):
        p.complete([])
    p._post.assert_not_called()
