import pytest
from starlette.responses import Response
from pyweb.http_entity_tag_contract import *
def test_bytes():
    assert etag_bytes(b"a")==etag_bytes(b"a")
    assert etag_bytes(b"a")!=etag_bytes(b"b")
def test_response():
    assert etag_response(Response(),'"x"').headers["etag"]=='"x"'
def test_headers():
    with pytest.raises(ValueError):etag_from_headers([(b"etag",b'"x"')]*2)
def test_conditional():
    assert etag_conditional_response("GET",'"x"',if_none_match='"x"').status_code==304
    assert etag_conditional_response("PUT",'"x"',if_match='"y"').status_code==412
def test_strong():
    with pytest.raises(ValueError):etag_require_strong('W/"x"')
