from pyweb.validation_unicode_text import unicode_digit_ascii, unicode_casefold, unicode_compare, unicode_space_normalize, unicode_control_positions, unicode_category_counts, unicode_safe_identifier, unicode_text_report, unicode_unique_texts, unicode_input_rule

def test_unicode_digit_ascii():
    assert unicode_digit_ascii('۱۲۳')=='123'


def test_unicode_casefold():
    assert unicode_casefold('Straße')=='strasse'


def test_unicode_compare():
    assert unicode_compare('É','e\u0301')


def test_unicode_space_normalize():
    assert unicode_space_normalize(' a\u00a0 b ')=='a b'


def test_unicode_control_positions():
    assert unicode_control_positions('a\nb')==(1,)


def test_unicode_category_counts():
    assert unicode_category_counts('a1')=={'Ll':1,'Nd':1}


def test_unicode_safe_identifier():
    assert unicode_safe_identifier('نام')


def test_unicode_text_report():
    assert unicode_text_report('é')['bytes']==2


def test_unicode_unique_texts():
    assert unicode_unique_texts(['Straße','STRASSE'])==('Straße',)


def test_unicode_input_rule():
    assert not unicode_input_rule()('a\x00')
