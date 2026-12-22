from pyweb.testing_mapping_assertions import *

def test_assert_keys():
    assert assert_keys({'x':1},['x']) == None


def test_assert_exact_keys():
    assert assert_exact_keys({'x':1},['x']) == None


def test_assert_absent_keys():
    assert assert_absent_keys({'x':1},['y']) == None


def test_assert_subset():
    assert assert_subset({'x':1,'y':2},{'x':1}) == None


def test_assert_value_types():
    assert assert_value_types({'x':1},{'x':int}) == None


def test_assert_non_null():
    assert assert_non_null({'x':1},['x']) == None


def test_assert_nested_value():
    assert assert_nested_value({'x':{'y':2}},['x','y'],2) == None


def test_assert_mapping_count():
    assert assert_mapping_count({'x':1},1) == None


def test_assert_unique_values():
    assert assert_unique_values({'x':1,'y':2}) == None


def test_assert_predicate_values():
    assert assert_predicate_values({'x':1},lambda v:v>0) == None
