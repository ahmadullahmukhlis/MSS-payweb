import pytest
from pyweb.validation import Validator

def test_in_rule_configuration():
    for rule in ("in:a,","in:,b","in:a,a"):
        with pytest.raises(ValueError):Validator({"kind":rule})
    validator=Validator({"kind":"in:a,b"})
    assert validator.passes({"kind":"a"})
    assert validator.fails({"kind":"c"})
