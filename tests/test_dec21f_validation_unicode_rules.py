from pyweb.validation_unicode_text import utf8_length,is_normalized,normalize_text,unicode_categories,has_format_characters,has_surrogates,unicode_letters,unicode_decimal_digits,single_line,require_clean_text

def test_utf8_length():
    assert utf8_length('é',minimum=2,maximum=2)

def test_is_normalized():
    assert not is_normalized('e\u0301')

def test_normalize_text():
    assert normalize_text('e\u0301')=='é'

def test_unicode_categories():
    assert unicode_categories('A1')==frozenset({'Lu','Nd'})

def test_has_format_characters():
    assert has_format_characters('a\u200b')

def test_has_surrogates():
    assert has_surrogates('\ud800')

def test_unicode_letters():
    assert unicode_letters('پښتو')

def test_unicode_decimal_digits():
    assert unicode_decimal_digits('۱۲۳')

def test_single_line():
    assert not single_line('a\u2028b')

def test_require_clean_text():
    assert require_clean_text('سلام')=='سلام'
