import pytest
from fastapi.testclient import TestClient
from pyweb import Application
from pyweb.validation import Rule, Validator, ValidationError


def test_allowlist_and_strict_types():
    v = Validator({'name': 'required|string|min:2|max:20', 'count': 'required|integer|min:0', 'active': 'boolean'})
    assert v.validate({'name': 'Ada', 'count': 0, 'active': False, 'admin': True}) == {'name': 'Ada', 'count': 0, 'active': False}
    with pytest.raises(ValidationError) as exc:
        v.validate({'name': 'x', 'count': True, 'active': 'false'})
    assert set(exc.value.errors) == {'name', 'count', 'active'}


def test_presence_nullable_and_sometimes():
    v = Validator({'name': 'sometimes|required|string', 'note': 'nullable|string', 'required': 'required|nullable|string'})
    assert v.validate({'required': 'yes', 'note': None}) == {'required': 'yes', 'note': None}
    with pytest.raises(ValidationError) as exc:
        v.validate({'name': ' ', 'required': None})
    assert set(exc.value.errors) == {'name', 'required'}


def test_cross_field_and_custom_rules():
    v = Validator({'email': 'required|email', 'password': ['required', 'string', 'same:confirmation', Rule(lambda value, _: len(value) >= 10, 'Too short.')], 'role': 'in:member,guest'})
    assert v.validate({'email': 'a@example.org', 'password': 'long-password', 'confirmation': 'long-password', 'role': 'member'})['role'] == 'member'
    with pytest.raises(ValidationError) as exc:
        v.validate({'email': 'bad', 'password': 'secret', 'confirmation': 'other', 'role': 'admin'})
    assert set(exc.value.errors) == {'email', 'password', 'role'}
    assert 'secret' not in str(exc.value.errors)


def test_invalid_configuration_and_payload():
    with pytest.raises(ValueError):
        Validator({'value': 'unknown'})
    v = Validator({'value': 'numeric'}, reject_unknown=True)
    for data in ([], {'value': float('nan')}, {'value': 1, 'extra': 2}):
        with pytest.raises(ValidationError):
            v.validate(data)


def test_http_validation():
    app = Application()
    validator = Validator({'email': 'required|email'})
    @app.post('/validate')
    def endpoint(data: dict):
        return validator.validate_http(data)
    with TestClient(app) as client:
        response = client.post('/validate', json={'email': 'private-invalid-value'})
        assert response.status_code == 422
        assert 'private-invalid-value' not in response.text
        assert response.json()['detail']['errors'] == {'email': ['Must be an email address.']}
        assert client.post('/validate', json={'email': 'a@example.org'}).json() == {'email': 'a@example.org'}
