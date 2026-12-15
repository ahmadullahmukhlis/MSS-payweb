from decimal import Decimal
import pytest
from pyweb.nova_csv_export import _cell

@pytest.mark.parametrize("value",[float("nan"),float("inf"),Decimal("NaN"),Decimal("-Infinity")])
def test_nonfinite_rejected(value):
    with pytest.raises(ValueError,match="Non-finite"):
        _cell(value)

def test_finite_values_preserved():
    assert _cell(Decimal("-1.25"))=="-1.25"
    assert _cell(-2.5)=="-2.5"
