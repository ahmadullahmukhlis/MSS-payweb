import pytest
from pyweb.http_client import ServiceHttp

def test_if_match_requires_strong_etag():
    with ServiceHttp("https://example.com") as client:
        assert dict(client.if_match('"rev-1"')._options.headers)["if-match"]=='"rev-1"'
        assert "if-match" not in dict(client._options.headers)
        for value in ('W/"rev-1"',"bad","\n"):
            with pytest.raises(ValueError):client.if_match(value)
