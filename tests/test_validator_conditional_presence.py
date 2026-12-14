import pytest

from pyweb.validation import Validator, ValidationError


def test_required_if_strict_string_matching():
    validator = Validator({
        'method': 'required|string',
        'account': 'required_if:method,bank,wire|nullable|string',
    })
    assert validator.validate({'method': 'card'}) == {'method': 'card'}
    assert validator.validate({'method': 'bank', 'account': '123'})['account'] == '123'
    for data in [{'method': 'bank'}, {'method': 'wire', 'account': None},
                 {'method': 'bank', 'account': '  '}]:
        with pytest.raises(ValidationError) as exc:
            validator.validate(data)
        assert exc.value.errors == {'account': ['Field is required.']}
    typed = Validator({'flag': 'boolean', 'value': 'required_if:flag,true|string'})
    assert typed.validate({'flag': True}) == {'flag': True}


def test_required_without_detects_missing_or_empty_not_zero():
    validator = Validator({'email': 'nullable|string',
                           'phone': 'required_without:email|string'})
    assert validator.validate({'email': 'a@b.example'}) == {'email': 'a@b.example'}
    for data in [{}, {'email': None}, {'email': ''}]:
        with pytest.raises(ValidationError) as exc:
            validator.validate(data)
        assert 'phone' in exc.value.errors
    assert validator.validate({'phone': '123'}) == {'phone': '123'}
    assert Validator({'n': 'integer', 'x': 'required_without:n|string'}).validate({'n': 0}) == {'n': 0}


def test_present_and_invalid_schema():
    validator = Validator({'note': 'present|nullable|string'})
    with pytest.raises(ValidationError) as exc:
        validator.validate({})
    assert exc.value.errors == {'note': ['Field must be present.']}
    assert validator.validate({'note': None}) == {'note': None}
    for spec in ['required_if:flag', 'required_if:,x', 'required_without:',
                 'sometimes|present', 'sometimes|required_if:flag,x']:
        with pytest.raises(ValueError):
            Validator({'field': spec})
