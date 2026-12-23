import pytest
from pyweb.validation import Validator, ValidationError

@pytest.fixture
def validator():
    return Validator({"name": "required|string"}, reject_unknown=True)


def test_validate_batch(validator):
    assert validator.validate_batch([{"name": "a"}, {"name": "b"}]) == [{"name": "a"}, {"name": "b"}]

def test_batch_report(validator):
    assert set(validator.batch_report([{"name": "ok"}, {}])["errors"]) == {1}

def test_validate_at(validator):
    assert validator.validate_at({"profile": {"name": "a"}}, "profile") == {"name": "a"}

def test_validate_with_defaults(validator):
    assert validator.validate_with_defaults({}, {"name": "default"}) == {"name": "default"}

def test_validate_mapped(validator):
    assert validator.validate_mapped({"fullName": "a"}, {"fullName": "name"}) == {"name": "a"}

def test_rule_messages(validator):
    assert validator.rule_messages("name") == ("Must be string.",)

def test_required_for(validator):
    assert validator.required_for({}) == ("name",)

def test_missing_required(validator):
    assert validator.missing_required({"name": ""}) == ("name",)

def test_validate_union(validator):
    assert validator.validate_union({"id": 1}, Validator({"id": "required|integer"})) == {"id": 1}

def test_validate_then(validator):
    assert validator.validate_then({"name": "a"}, lambda row: row["name"].upper()) == "A"

def test_alias_collision(validator):
    with pytest.raises(ValidationError):
        validator.validate_mapped({"name": "a", "fullName": "b"}, {"fullName": "name"})

def test_nested_errors(validator):
    with pytest.raises(ValidationError) as exc:
        validator.validate_at({"profile": {}}, "profile")
    assert "profile.name" in exc.value.errors

def test_batch_budget(validator):
    with pytest.raises(ValueError):
        validator.validate_batch([{}, {}], maximum=1)
