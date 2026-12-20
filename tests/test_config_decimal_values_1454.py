import pytest
from decimal import Decimal
from pyweb.config_decimal_values import decimal_value
def test_values():
    assert decimal_value("0.10")==Decimal("0.10")
    assert decimal_value(2)==Decimal(2)
    assert decimal_value("1",minimum=Decimal(1))==Decimal(1)
    with pytest.raises(ValueError): decimal_value("NaN")
    with pytest.raises(ValueError): decimal_value("3",maximum=Decimal(2))
