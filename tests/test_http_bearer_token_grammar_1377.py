import pytest
from pyweb.http_client import ServiceHttp

def test_bearer_credential_syntax():
    with ServiceHttp("https://example.com") as client:
        for token in ("","a b","é",chr(127),"a=b","a\r\n"):
            with pytest.raises(ValueError):client.with_token(token)
        assert dict(client.with_token("abc.def_123")._options.headers)["authorization"]=="Bearer abc.def_123"
        assert "authorization" not in dict(client._options.headers)
