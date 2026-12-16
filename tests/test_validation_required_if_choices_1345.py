import pytest
from pyweb.validation import Validator

def test_required_if_configuration():
    with pytest.raises(ValueError):Validator({"email":"required_if:kind,a,a"})
    validator=Validator({"email":"required_if:kind,a,b|email"})
    assert validator.fails({"kind":"a"})
    assert validator.passes({"kind":"c"})
    assert validator.passes({"kind":"b","email":"x@example.com"})
