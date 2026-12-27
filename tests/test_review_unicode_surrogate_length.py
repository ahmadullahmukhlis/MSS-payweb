from pyweb.validation_unicode_text import text_length

def test_text_length_scalar_validation():
    assert not text_length(chr(0xd800))
    assert text_length("e\u0301",minimum=1,maximum=1)
