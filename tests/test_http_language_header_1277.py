import pytest
from pyweb.http_client import ServiceHttp

def test_language_selection():
    with ServiceHttp("https://example.com") as client:
        child=client.accept_language("ps-AF")
        assert dict(child._options.headers)["accept-language"]=="ps-AF"
        assert "accept-language" not in dict(client._options.headers)
        for value in ("","en\n","en,ps",None):
            with pytest.raises(ValueError):client.accept_language(value)
