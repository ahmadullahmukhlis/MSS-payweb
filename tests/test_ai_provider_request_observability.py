import pytest
from pyweb.ai_provider_request_observability import ObservedProvider
def test_metrics():
    class Provider:
        def embed(self,text):return [1,0]
        def complete(self,messages):raise RuntimeError("synthetic")
    records=[]
    provider=ObservedProvider(Provider(),records.append,clock=lambda:1)
    assert provider.embed("private")==[1,0]
    with pytest.raises(RuntimeError):provider.complete([])
    assert [r["outcome"] for r in records]==["completed","failed"]
    assert "private" not in str(records)
