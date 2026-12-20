from pyweb.validation_unicode_text import text_length,contains_control
def test_text():
    assert text_length("e\u0301",minimum=1,maximum=1)
    assert not text_length("e\u0301",maximum=1,normalization="NFD")
    assert not text_length(1)
    assert contains_control("a\x00")
    assert not contains_control("a\n",allow_line_breaks=True)
