import pytest
from pyweb.http_media_type_validation import strict_media_parameters

def test_tokens_and_quoted_values():
    assert strict_media_parameters('text/plain; Charset=utf-8; title="a;b\\"c"') == {
        "charset": "utf-8", "title": 'a;b"c'}
    assert strict_media_parameters("application/json") == {}
    assert strict_media_parameters('text/plain; empty=""') == {"empty": ""}

@pytest.mark.parametrize("value", ["text/plain;", "text/plain; a", "text/plain; a=",
    "text/plain; a=one two", 'text/plain; a="unfinished', "text/plain; a=b; A=c",
    "text/plain; a=b;", "text/*", "text/plain\n", 'text/plain; a="x"junk'])
def test_malformed_parameters(value):
    with pytest.raises(ValueError):
        strict_media_parameters(value)

def test_budget():
    with pytest.raises(ValueError):
        strict_media_parameters("text/plain; a=b", maximum_parameters=0)
