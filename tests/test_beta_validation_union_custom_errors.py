import pytest
from pyweb.validation import Validator,ValidationError


def test_union_errors_use_configured_messages():
    first=Validator({"name":"required|string"}).with_messages({
        ("_payload","No validation alternative matched."):"No matching schema.",
        ("_payload","Multiple validation alternatives matched."):"Ambiguous schema.",
    })
    second=Validator({"count":"required|integer"})
    for method in (first.validate_union,first.validate_exclusive_union):
        with pytest.raises(ValidationError) as exc:
            method({"unknown":True},second)
        assert exc.value.errors=={"_payload":["No matching schema."]}
        assert method({"count":2},second)=={"count":2}
    with pytest.raises(ValidationError) as exc:
        first.validate_exclusive_union({"name":"Ada"},Validator({"name":"required|string"}))
    assert exc.value.errors=={"_payload":["Ambiguous schema."]}
