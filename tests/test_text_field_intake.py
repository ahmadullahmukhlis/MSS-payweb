import pytest
from pyweb.text_field_intake import normalize_fields

def run(data, **kwargs):
    return normalize_fields(data, fields=["name"], **kwargs)

def test_nfc():
    assert run({'name': 'e\u0301'}) == {'name': 'é'}

def test_newlines():
    assert run({'name': 'a\r\nb'}) == {'name': 'a\nb'}

def test_trim_opt_in():
    assert run({'name': ' a '}, strip=True) == {'name': 'a'}

def test_unknown_field():
    with pytest.raises(ValueError): run({'other': 'a'})

def test_required_field():
    with pytest.raises(ValueError): run({}, required=['name'])

def test_utf8_budget():
    with pytest.raises(ValueError): run({'name': 'é'}, max_bytes=1)

def test_control_rejection():
    with pytest.raises(ValueError): run({'name': 'a\x00'})

def test_blank_policy():
    with pytest.raises(ValueError): run({'name': ' '}, allow_blank=False)

def test_type_rejection():
    with pytest.raises(TypeError): run({'name': 3})

def test_non_mutating():
    data = {'name': ' a '}
    assert run(data, strip=True) == {'name': 'a'}
    assert data == {'name': ' a '}
