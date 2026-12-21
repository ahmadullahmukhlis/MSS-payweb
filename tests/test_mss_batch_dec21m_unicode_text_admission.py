from pyweb import validation_unicode_text as m
import pytest

def test_unicode_blank():
    assert m.unicode_blank('\u2003\t')

def test_unicode_nonblank():
    assert m.unicode_nonblank('سلام') and not m.unicode_nonblank(' ')

def test_unicode_alphanumeric():
    assert m.unicode_alphanumeric('سلام۱۲')

def test_unicode_mark_positions():
    assert m.unicode_mark_positions('e\u0301')==(1,)

def test_unicode_format_positions():
    assert m.unicode_format_positions('a\u200db')==(1,)

def test_unicode_bidi_controls():
    assert m.unicode_bidi_controls('a\u202eb')==(1,)

def test_unicode_prefix():
    assert m.unicode_prefix('Straße','STRASS')

def test_unicode_suffix():
    assert m.unicode_suffix('Café','FE\u0301')

def test_unicode_contains():
    assert m.unicode_contains('Straße','SS')

def test_unicode_clean_normalized():
    assert m.unicode_clean_normalized('e\u0301')=='é'

def test_disallowed_format():
    with pytest.raises(ValueError): m.unicode_clean_normalized('a\u202eb')
