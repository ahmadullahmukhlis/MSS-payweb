import pytest
from pyweb.validation import Validator

def test_required_unless_rejects_duplicate_choices():
    with pytest.raises(ValueError):Validator({"name":"required_unless:kind,a,a"})
    validator=Validator({"name":"required_unless:kind,a,b|string"})
    assert validator.passes({"kind":"a"})
    assert validator.fails({"kind":"c"})
    assert validator.passes({"kind":"c","name":"value"})
