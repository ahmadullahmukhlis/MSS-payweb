import pytest
from pyweb.http_client import ServiceHttp

def test_idempotency_key_is_validated_and_immutable():
    with ServiceHttp("https://example.com") as service:
        operation=service.with_idempotency_key("order:123")
        assert dict(operation._options.headers)["idempotency-key"]=="order:123"
        assert "idempotency-key" not in dict(service._options.headers)
        for key in ("","a\nb","x"*256):
            with pytest.raises(ValueError):service.with_idempotency_key(key)
