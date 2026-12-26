import pytest
from pyweb.validation_catalog import compile_extra

@pytest.mark.parametrize("value", ["application/json", "text/plain", "application/vnd.api+json", "application/x.test$"])
def test_valid_media_type(value):
    assert compile_extra("http_media_type").check(value, {})

@pytest.mark.parametrize("value", ["text", "text/", "/plain", "text/plain; charset=utf-8", "text/white space", "text/plain\n", None])
def test_invalid_media_type(value):
    assert not compile_extra("http_media_type").check(value, {})
