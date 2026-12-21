from pyweb.text_normalization import normalize_space_separators, strip_zero_width_spaces, strip_line_trailing_space, dedent_text, strip_blank_edges, unicode_name_inventory, unicode_scriptless_ascii, casefold_contains, normalize_for_lookup, utf8_prefix_and_rest

def test_normalize_space_separators():
    assert normalize_space_separators('a\u00a0b') == 'a b'

def test_strip_zero_width_spaces():
    assert strip_zero_width_spaces('\ufeffa\u200bb') == 'ab'

def test_strip_line_trailing_space():
    assert strip_line_trailing_space('a \r\nb\t') == 'a\nb'

def test_dedent_text():
    assert dedent_text('  a\n  b') == 'a\nb'

def test_strip_blank_edges():
    assert strip_blank_edges('\n  a\n\n') == '  a'

def test_unicode_name_inventory():
    assert unicode_name_inventory('Aé') == ('LATIN CAPITAL LETTER A','LATIN SMALL LETTER E WITH ACUTE')

def test_unicode_scriptless_ascii():
    assert unicode_scriptless_ascii('café') == 'cafe'

def test_casefold_contains():
    assert casefold_contains('Straße','STRASSE') == True

def test_normalize_for_lookup():
    assert normalize_for_lookup(' ＡＢＣ  D ') == 'abc d'

def test_utf8_prefix_and_rest():
    assert utf8_prefix_and_rest('aéz',2) == ('a','éz')
