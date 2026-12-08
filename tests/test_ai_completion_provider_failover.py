import pytest,httpx
from pyweb.ai_completion_provider_failover import CompletionFailover

class Provider:
    def __init__(self,result):self.result=result
    def complete(self,messages):
        if isinstance(self.result,Exception):raise self.result
        return self.result
    def embed(self,text):return [1,0]

def test_failover():
    first=Provider(httpx.ConnectError("unavailable"))
    chain=CompletionFailover([first,Provider("answer")])
    assert chain.complete([])=="answer"
    assert chain.embed("query")==[1,0]
    with pytest.raises(ValueError):CompletionFailover([])
    with pytest.raises(ValueError):CompletionFailover([Provider(ValueError("invalid")),Provider("answer")]).complete([])
