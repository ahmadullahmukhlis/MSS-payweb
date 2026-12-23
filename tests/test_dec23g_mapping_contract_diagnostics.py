import pytest
from pyweb.testing_mapping_assertions import *

def test_assert_mapping_path():
    assert assert_mapping_path({"a":{"b":3}},["a","b"])==3

def test_assert_mapping_path_absent():
    assert assert_mapping_path_absent({"a":{}},["a","b"]) is None

def test_assert_mapping_exact_types():
    assert assert_mapping_exact_types({"x":1},{"x":int}) is None

def test_assert_mapping_disjoint():
    assert assert_mapping_disjoint({"a":1},{"b":2}) is None

def test_assert_mapping_unchanged():
    assert assert_mapping_unchanged({"a":1,"b":2},{"a":1,"b":3},except_keys=["b"]) is None

def test_assert_mapping_changes():
    assert assert_mapping_changes({"a":1,"b":2},{"a":3,"c":4},added=["c"],removed=["b"],changed=["a"]) is None

def test_assert_mapping_values_in():
    assert assert_mapping_values_in({"a":"ok"},["ok","failed"]) is None

def test_assert_mapping_key_order():
    assert assert_mapping_key_order({"a":1,"b":2},["a","b"]) is None

def test_assert_mapping_predicates():
    assert assert_mapping_predicates({"x":1},{"x":lambda v:v>0}) is None

def test_assert_mapping_redacted():
    assert assert_mapping_redacted({"token":"[REDACTED]"},["token"]) is None

def test_missing_nested_path():
    with pytest.raises(AssertionError): assert_mapping_path({"a":{}},["a","b"])
def test_bool_is_not_int():
    with pytest.raises(AssertionError): assert_mapping_exact_types({"a":True},{"a":int})
def test_unexpected_change():
    with pytest.raises(AssertionError): assert_mapping_unchanged({"a":1},{"a":2})
def test_redaction_fails_without_echoing_value():
    with pytest.raises(AssertionError,match="not redacted"): assert_mapping_redacted({"token":"sensitive"},["token"])
