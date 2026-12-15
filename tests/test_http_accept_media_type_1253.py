import pytest
from pyweb.http_client import ServiceHttp

def test_custom_accept_header():
    with ServiceHttp("https://example.com") as service:
        child=service.accept("application/problem+json")
        assert dict(child._options.headers)["accept"]=="application/problem+json"
        assert "accept" not in dict(service._options.headers)
        assert dict(service.accept("*/*")._options.headers)["accept"]=="*/*"
        for value in ("","*/json","text/plain\n","text/plain;"):
            with pytest.raises(ValueError):service.accept(value)
