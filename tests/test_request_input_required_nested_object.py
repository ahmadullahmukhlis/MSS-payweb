import pytest
from pyweb.request_input import RequestInput
from pyweb.validation import ValidationError

def test_nested_required_object_is_isolated():
    data = RequestInput({"profile": {"name": "A"}})
    nested = data.required_nested("profile").merge({"name": "B"})
    assert nested.string("name") == "B"
    assert data.path("profile.name") == "A"

def test_missing_required_nested_object():
    with pytest.raises(KeyError):
        RequestInput({}).required_nested("profile")

@pytest.mark.parametrize("value", [None, [], "invalid"])
def test_required_nested_rejects_nonobjects(value):
    with pytest.raises(ValueError):
        RequestInput({"profile": value}).required_nested("profile")

def test_nested_validation_projects_and_prefixes_errors():
    rules = {"name": "required|string"}
    with pytest.raises(ValidationError) as exc:
        RequestInput({"profile": {}}).validated_nested("profile", rules)
    assert "profile.name" in exc.value.errors
    data = RequestInput({"profile": {"name": "A", "extra": True}})
    with pytest.raises(ValidationError):
        data.validated_nested("profile", rules)
    assert data.validated_nested("profile", rules, reject_unknown=False).all() == {"name": "A"}
