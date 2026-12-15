import pytest
from pyweb.http_client import ServiceHttp

def test_content_type_selection_is_immutable():
    with ServiceHttp("https://example.com") as client:
        child=client.as_content_type("application/xml")
        assert dict(child._options.headers)["content-type"]=="application/xml"
        assert "content-type" not in dict(client._options.headers)
        for value in ("*/*","text/plain\n","",None):
            with pytest.raises(ValueError):client.as_content_type(value)
