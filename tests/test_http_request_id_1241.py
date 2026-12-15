import pytest
from pyweb.http_client import ServiceHttp

def test_request_id_header_is_validated():
    with ServiceHttp("https://example.com") as service:
        child=service.with_request_id("trace:123")
        assert dict(child._options.headers)["x-request-id"]=="trace:123"
        assert "x-request-id" not in dict(service._options.headers)
        for value in ("","a\nb","x"*129):
            with pytest.raises(ValueError):service.with_request_id(value)
