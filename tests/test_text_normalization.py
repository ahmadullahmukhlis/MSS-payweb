import pytest
from pyweb.text_normalization import *

def test_nfc():
    assert nfc('e\u0301')=='é'

def test_nfkc():
    assert nfkc('１２')=='12'

def test_casefold_text():
    assert casefold_text('Straße')=='strasse'

def test_collapse_whitespace():
    assert collapse_whitespace(' a  b ')=='a b'

def test_normalize_newlines():
    assert normalize_newlines('a\r\nb\r')=='a\nb\n'

def test_strip_marks():
    assert strip_marks('é')=='e'

def test_strip_controls():
    assert strip_controls('a\x00b')=='ab'

def test_decimal_digits():
    assert decimal_digits('۱۲۳')=='123'

def test_words():
    assert words('one, two')==['one','two']

def test_word_count():
    assert word_count('a b')==2

def test_utf8_length():
    assert utf8_length('é')==2

def test_truncate_utf8():
    assert truncate_utf8('aé',2)=='a'
