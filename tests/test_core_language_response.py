import pytest
from starlette.responses import Response
from pyweb.http_content_language_contract import *
def test_parse_fields():
    assert content_language_from_headers([(b"content-language",b"en"),(b"Content-Language",b"fa")])==("en","fa")
def test_headers():
    assert content_language_headers(["EN"])=={"Content-Language":"en"}
def test_response():
    assert content_language_response(Response(),["ps"]).headers["content-language"]=="ps"
def test_require():
    with pytest.raises(ValueError):content_language_require([], "en")
def test_select():
    assert content_language_select_response(Response(),["en-us"],["en"]).headers["content-language"]=="en-us"
