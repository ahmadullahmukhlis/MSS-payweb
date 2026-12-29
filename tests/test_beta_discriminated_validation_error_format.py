import pytest
from pyweb.validation import Validator,ValidationError


def test_discriminated_validation_formats_schema_specific_errors():
    validator=Validator({"kind":"required|string"}).with_messages({
        ("kind","Unknown discriminator."):"Unsupported kind.",
        ("_payload","Must be an object."):"Expected an object.",
    })
    variants={"person":Validator({"kind":"required|string","name":"required|string"})}
    for payload,expected in (([],{"_payload":["Expected an object."]}),({"kind":"other"},{"kind":["Unsupported kind."]})):
        with pytest.raises(ValidationError) as exc:
            validator.validate_discriminated(payload,"kind",variants)
        assert exc.value.errors==expected
    assert validator.validate_discriminated({"kind":"person","name":"Ada"},"kind",variants)=={"kind":"person","name":"Ada"}
    with pytest.raises(ValidationError) as exc:
        validator.validate_discriminated({"kind":"person"},"kind",variants)
    assert "name" in exc.value.errors
