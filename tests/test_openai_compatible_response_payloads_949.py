from unittest.mock import Mock
import pytest
from pyweb.ai import OpenAICompatible

def provider(result):
    p=object.__new__(OpenAICompatible);p.model="chat";p.embedding_model="embed"
    p._post=Mock(return_value=result)
    return p

@pytest.mark.parametrize("payload",[{},{"choices":[]},{"choices":[{"message":{"content":None}}]}])
def test_invalid_completion(payload):
    with pytest.raises(ValueError,match="Invalid completion response"):provider(payload).complete([])

@pytest.mark.parametrize("vector",[[],[True],[float("inf")],["1"],[10**1000]])
def test_invalid_embedding(vector):
    with pytest.raises(ValueError,match="Invalid embedding response"):
        provider({"data":[{"embedding":vector}]}).embed("hello")

def test_valid_responses():
    assert provider({"choices":[{"message":{"content":"ok"}}]}).complete([])=="ok"
    assert provider({"data":[{"embedding":[1,.5]}]}).embed("hello")==[1,.5]
