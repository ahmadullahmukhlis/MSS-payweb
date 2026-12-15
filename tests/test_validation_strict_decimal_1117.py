import pytest
from pyweb.validation import Validator

def test_decimal_places_preserves_textual_precision():
    v=Validator({"amount":"required|decimal_places:2,4"})
    for value in ("10.00","-1.2345","+0.001"):
        assert v.passes({"amount":value})
    for value in ("10","10.0","10.00000","1e-2",1.25,True):
        assert v.fails({"amount":value})
    with pytest.raises(ValueError):Validator({"amount":"decimal_places:4,2"})
