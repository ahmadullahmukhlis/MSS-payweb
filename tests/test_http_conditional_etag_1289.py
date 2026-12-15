import pytest
from pyweb.http_client import ServiceHttp

def test_conditional_etag_header():
    with ServiceHttp("https://example.com") as client:
        child=client.if_none_match('W/"revision-1"')
        assert dict(child._options.headers)["if-none-match"]=='W/"revision-1"'
        assert "if-none-match" not in dict(client._options.headers)
        assert dict(client.if_none_match("*")._options.headers)["if-none-match"]=="*"
        for value in ("bad",'""\n','"a", "b"'):
            with pytest.raises(ValueError):client.if_none_match(value)
