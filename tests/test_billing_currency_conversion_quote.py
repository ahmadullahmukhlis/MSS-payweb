import pytest
from pyweb.billing_currency_conversion_quote import convert_minor

def test_convert():
    assert convert_minor(100,"1.5",source_digits=2,target_digits=2)==150
    assert convert_minor(1,"2.5",source_digits=2,target_digits=2)==2
    assert convert_minor(100,"150",source_digits=2,target_digits=0)==150
    with pytest.raises(ValueError):convert_minor(100,"NaN",source_digits=2,target_digits=2)
