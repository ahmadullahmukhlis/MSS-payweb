from unittest.mock import Mock
import httpx
import pytest
from pyweb.http_circuit_client import CircuitHttp,CircuitOpen
def test_circuit():
    client=Mock();breaker=Mock();breaker.permits.return_value=True
    client.request.return_value=httpx.Response(503)
    wrapped=CircuitHttp(client,breaker)
    assert wrapped.get("/").status_code==503
    breaker.failure.assert_called_once()
    client.request.return_value=httpx.Response(200)
    wrapped.get("/")
    breaker.reset.assert_called_once()
    breaker.permits.return_value=False
    with pytest.raises(CircuitOpen):wrapped.get("/")
    assert client.request.call_count==2
