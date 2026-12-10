import pytest
from pyweb.ai_embedding_input_byte_limit import BoundedEmbeddingProvider
def test_limit():
    class Provider:
        def embed(self,text):return [1,0]
    p=BoundedEmbeddingProvider(Provider(),max_bytes=4)
    assert p.embed("test")==[1,0]
    with pytest.raises(ValueError):p.embed("سلام")
    with pytest.raises(ValueError):p.embed(" ")
