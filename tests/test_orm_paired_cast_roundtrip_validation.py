import pytest
from pyweb.orm_attribute_cast_registry import AttributeCasts

def test_roundtrip():
    casts=AttributeCasts({"amount":int},{"amount":str})
    assert casts.require_roundtrip({"amount":"12"},required=["amount"])=={"amount":12}
    with pytest.raises(ValueError):casts.require_roundtrip({"amount":"012"})
    with pytest.raises(ValueError):casts.require_roundtrip({},required=["amount"])
