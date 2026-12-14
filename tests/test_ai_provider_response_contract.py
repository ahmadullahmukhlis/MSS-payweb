import pytest
from pyweb.ai_provider_response_contract import CheckedProvider
def test_contract():
    class Provider:
        def complete(self,m):return "hello"
        def embed(self,t):return [1.,float("nan")]
    checked=CheckedProvider(Provider(),dimensions=2,max_output_bytes=4)
    with pytest.raises(ValueError):checked.complete([])
    with pytest.raises(ValueError):checked.embed("test")
