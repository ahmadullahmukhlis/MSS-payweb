import pytest
from pyweb.validation import Validator, ValidationError

def test_nested_array_projects_validated_fields():
    v = Validator({"quantity": "required|integer|min:1"})
    assert v.validate_array_at({"items": [{"quantity": 2, "ignored": True}, {"quantity": 3}]}, "items") == [{"quantity": 2}, {"quantity": 3}]
    assert v.validate_array_at({"items": []}, "items") == []

def test_nested_array_aggregates_indexed_errors():
    v = Validator({"quantity": "required|integer|min:1"})
    with pytest.raises(ValidationError) as exc:
        v.validate_array_at({"items": [{"quantity": 0}, {}, None]}, "items")
    assert set(exc.value.errors) == {"items.0.quantity", "items.1.quantity", "items.2"}

@pytest.mark.parametrize("payload", [{}, {"items": {}}, {"items": [1, 2]}])
def test_nested_array_validates_structure_and_budget(payload):
    with pytest.raises(ValidationError):
        Validator({}).validate_array_at(payload, "items", maximum=1)

def test_nested_array_preserves_custom_field_messages():
    v = Validator({"quantity": "required"}).with_messages({("quantity", "Field is required."): "Quantity required"})
    with pytest.raises(ValidationError) as exc:
        v.validate_array_at({"items": [{}]}, "items")
    assert exc.value.errors == {"items.0.quantity": ["Quantity required"]}
