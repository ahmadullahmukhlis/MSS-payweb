from pyweb.validation_decimal_precision import valid_precision
def test_precision():
    assert valid_precision("12.34",precision=4,scale=2)
    assert not valid_precision("123.45",precision=4,scale=2)
    assert not valid_precision("1.234",precision=4,scale=2)
    assert valid_precision("0.12",precision=2,scale=2)
    assert not valid_precision("NaN",precision=4,scale=2)
