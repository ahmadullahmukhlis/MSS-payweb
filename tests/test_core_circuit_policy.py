import httpx
import pytest
from pyweb.http_circuit_client import CircuitHttp
class Breaker:
    def permits(self):return True
    def failure(self):pass
    def reset(self):pass
class Client:
    def request(self,method,path,**kw):
        return httpx.Response(503 if path=="/bad" else 200,request=httpx.Request(method,"https://example.com"+path))
@pytest.mark.parametrize("method",["patch","head","options"])
def test_methods(method):
    assert getattr(CircuitHttp(Client(),Breaker()),method)("/").request.method==method.upper()
def test_policy():
    c=CircuitHttp(Client(),Breaker())
    assert c.with_failure_statuses([500]).statuses=={500}
    assert 500 not in c.statuses
def test_checked():
    with pytest.raises(httpx.HTTPStatusError):CircuitHttp(Client(),Breaker()).request_checked("GET","/bad")
