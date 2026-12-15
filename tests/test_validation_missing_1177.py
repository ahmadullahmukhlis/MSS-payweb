import pytest
from pyweb.validation import Validator,ValidationError

def test_missing_field_rule():
    validator=Validator({"name":"required|string","internal":"missing"})
    assert validator.validate({"name":"A"})=={"name":"A"}
    for value in (None,"",False,1):
        with pytest.raises(ValidationError) as exc:validator.validate({"name":"A","internal":value})
        assert "internal" in exc.value.errors
