from decimal import Decimal
import pytest
from pyweb.config_decimal_values import decimal_value

def test_decimal_bounds():
    assert decimal_value("1.25",minimum=1,maximum=2)==Decimal("1.25")
    with pytest.raises(ValueError):decimal_value("1",minimum=2,maximum=1)
    with pytest.raises(ValueError):decimal_value("1",minimum=Decimal("NaN"))
