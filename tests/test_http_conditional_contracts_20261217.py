import pytest
from pyweb import http_conditional as c

@pytest.mark.parametrize("value", ['"a"\n,"b"', '"a",\u00a0"b"', None, '"a"\r', '"a",'])
def test_invalid_tag_list(value):
    with pytest.raises(ValueError):
        c.parse_etags(value)

@pytest.mark.parametrize("value", ['"unterminated', '"a b"', None])
def test_invalid_identical_tags_do_not_match(value):
    assert not c.strong_match(value,value)
    assert not c.weak_match(value,value)

def test_weak_and_strong_comparison():
    assert c.weak_match('W/"abc"','"abc"')
    assert not c.strong_match('W/"abc"','"abc"')

def test_tag_with_comma_and_ows():
    assert c.parse_etags(' "a,b",\tW/"c" ') == ('"a,b"','W/"c"')
