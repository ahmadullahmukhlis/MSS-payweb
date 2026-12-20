import pytest
from pyweb.validation_record_intake import admit_records

def run(rows, **kwargs):
    return admit_records(rows, required=["id"], allowed=["id", "name"], identity="id", **kwargs)

def test_valid_records():
    assert run([{'id': 1}]) == [{'id': 1}]

def test_empty_records():
    assert run([]) == []

def test_required_identity():
    with pytest.raises(ValueError): run([{}])

def test_unknown_key():
    with pytest.raises(ValueError): run([{'id': 1, 'unknown': 0}])

def test_duplicate_identity():
    with pytest.raises(ValueError): run([{'id': 1}, {'id': 1}])

def test_boolean_identity():
    with pytest.raises(ValueError): run([{'id': True}])

def test_row_limit():
    with pytest.raises(ValueError): run([{'id': 1}, {'id': 2}], maximum=1)

def test_invalid_row():
    with pytest.raises(ValueError): run([None])

def test_field_validator():
    with pytest.raises(ValueError): run([{'id': 1, 'name': ''}], validators={'name': bool})

def test_copies_rows():
    row = {'id': 1}
    assert run([row])[0] is not row
