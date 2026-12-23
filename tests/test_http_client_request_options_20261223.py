import httpx
import pytest
from pyweb.http_client import ServiceHttp

@pytest.fixture
def configured():
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200))) as client:
        yield ServiceHttp("https://example.test", client=client)


def test_accept_pdf(configured):
    assert configured.accept_pdf()._options.headers == (("accept", "application/pdf"),)

def test_accept_binary(configured):
    assert dict(configured.accept_binary()._options.headers)["accept"] == "application/octet-stream"

def test_accept_event_stream(configured):
    assert dict(configured.accept_event_stream()._options.headers)["accept"] == "text/event-stream"

def test_as_xml(configured):
    assert dict(configured.as_xml()._options.headers)["content-type"] == "application/xml"

def test_as_ndjson(configured):
    assert dict(configured.as_ndjson()._options.headers)["content-type"] == "application/x-ndjson"

def test_with_accept_encoding(configured):
    assert dict(configured.with_accept_encoding("gzip", "identity")._options.headers)["accept-encoding"] == "gzip, identity"

def test_with_prefer_wait(configured):
    assert dict(configured.with_prefer_wait(10)._options.headers)["prefer"] == "wait=10"

def test_with_content_digest(configured):
    assert dict(configured.with_content_digest(b"")._options.headers)["content-digest"] == "sha-256=:47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU=:"

def test_with_no_transform(configured):
    assert dict(configured.with_no_transform()._options.headers)["cache-control"] == "no-transform"

def test_without_conditionals(configured):
    assert "if-match" not in dict(configured.with_headers({"If-Match": '"a"'}).without_conditionals()._options.headers)

def test_original_is_unchanged(configured):
    configured.accept_pdf()
    assert configured._options.headers == ()

def test_invalid_preferences(configured):
    with pytest.raises(ValueError):
        configured.with_prefer_wait(True)
    with pytest.raises(ValueError):
        configured.with_accept_encoding("gzip\r\n")
