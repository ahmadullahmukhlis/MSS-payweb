import pytest
from pyweb.ai_embedding_input_byte_limit import BoundedEmbeddingProvider
class Provider:
    def __init__(self,value=(1,0)):self.value=value;self.calls=[]
    def embed(self,text):self.calls.append(text);return self.value
    def complete(self,messages):return messages

def test_legacy():
    assert BoundedEmbeddingProvider(Provider()).embed('x')==(1,0)

def test_exact_bytes():
    assert BoundedEmbeddingProvider(Provider(),max_bytes=2).embed('é')==(1,0)

def test_byte_overflow():
    p=Provider()
    with pytest.raises(ValueError):BoundedEmbeddingProvider(p,max_bytes=1).embed('é')
    assert not p.calls

def test_invalid_unicode():
    with pytest.raises(ValueError):BoundedEmbeddingProvider(Provider()).embed(chr(0xd800))

def test_blank():
    with pytest.raises(ValueError):BoundedEmbeddingProvider(Provider()).embed(' ')

def test_dimension_match():
    assert BoundedEmbeddingProvider(Provider(),dimension=2).embed('x')==[1,0]

def test_dimension_mismatch():
    with pytest.raises(ValueError):BoundedEmbeddingProvider(Provider(),dimension=3).embed('x')

def test_nonfinite():
    with pytest.raises(ValueError):BoundedEmbeddingProvider(Provider([float('inf')]),dimension=1).embed('x')

def test_boolean_vector():
    with pytest.raises(ValueError):BoundedEmbeddingProvider(Provider([True]),dimension=1).embed('x')

def test_completion_forwarded():
    assert BoundedEmbeddingProvider(Provider()).complete(['x'])==['x']
