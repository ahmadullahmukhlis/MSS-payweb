import pytest
from pyweb.json_document_admission import admit_json_document


def test_object_root():
    assert admit_json_document('{"a":1}') == {'a': 1}

def test_array_policy():
    assert admit_json_document('[1]', root_type=list) == [1]

def test_wrong_root():
    with pytest.raises(ValueError): admit_json_document('[]')

def test_duplicate_keys():
    with pytest.raises(ValueError): admit_json_document('{"a":1,"a":2}')

def test_nested_duplicate():
    with pytest.raises(ValueError): admit_json_document('{"a":{"b":1,"b":2}}')

def test_byte_limit():
    with pytest.raises(ValueError): admit_json_document('{"a":"é"}', max_bytes=9)

def test_depth_limit():
    with pytest.raises(ValueError): admit_json_document('{"a":{"b":1}}', max_depth=2)

def test_node_limit():
    with pytest.raises(ValueError): admit_json_document('{"a":1,"b":2}', max_nodes=2)

def test_constant_rejection():
    with pytest.raises(ValueError): admit_json_document('{"a":NaN}')

def test_overflow_rejection():
    with pytest.raises(ValueError): admit_json_document('{"a":1e999}')
