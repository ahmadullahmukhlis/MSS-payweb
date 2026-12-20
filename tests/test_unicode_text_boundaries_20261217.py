import pytest
from pyweb import text_normalization as m

def test_is_normalized():
    assert not m.is_normalized("e\u0301")

def test_unicode_categories():
    assert m.unicode_categories("a1")=={"Ll":1,"Nd":1}

def test_has_bidi_controls():
    assert m.has_bidi_controls("a\u202e")

def test_strip_bidi_controls():
    assert m.strip_bidi_controls("a\u202eb")=="ab"

def test_require_utf8_budget():
    with pytest.raises(ValueError):
        m.require_utf8_budget("é",1)

def test_split_utf8():
    assert m.split_utf8("aéz",2)==["a","é","z"]

def test_line_count():
    assert m.line_count("a\r\nb\r")==2

def test_nonblank_lines():
    assert m.nonblank_lines("a\n \nb")==("a","b")

def test_normalized_equal():
    assert m.normalized_equal("É","e\u0301",ignore_case=True)

def test_byte_offsets():
    assert m.byte_offsets("aé🙂")== (0,1,3,7)
