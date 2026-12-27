import pytest
from pyweb.validation import Validator, ValidationError

def test_variant_selection():
    common = Validator({"kind": "required|string"}, reject_unknown=True)
    variants = {
        "email": Validator({"kind": "required|string", "email": "required|email"}, reject_unknown=True),
        "phone": Validator({"kind": "required|string", "phone": "required|string"}, reject_unknown=True),
    }
    assert common.validate_discriminated({"kind": "email", "email": "a@example.com"}, "kind", variants)["email"] == "a@example.com"
    for data in ({"kind": "email"}, {"kind": "other"}, {"kind": "phone", "email": "a@example.com"}, {}):
        with pytest.raises(ValidationError):
            common.validate_discriminated(data, "kind", variants)

@pytest.mark.parametrize("variants", [{}, {"a": object()}, {"a": Validator({"other": "string"})}])
def test_invalid_variants(variants):
    with pytest.raises(ValueError):
        Validator({"kind": "string"}).validate_discriminated({"kind": "a"}, "kind", variants)
