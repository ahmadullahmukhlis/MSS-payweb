from pyweb import validation_array_cardinality as m
import pytest

def test_array_contains_none():
    assert m.array_contains_none([1,2],[3])

def test_array_all():
    assert m.array_all([2,4],lambda x:x%2==0)

def test_array_any():
    assert m.array_any([1,2],lambda x:x==2)

def test_array_none():
    assert m.array_none([1,3],lambda x:x==2)

def test_array_match_indices():
    assert m.array_match_indices([1,2,2],lambda x:x==2)==(1,2)

def test_array_distinct_strict():
    assert m.array_distinct_strict([1,True]) and not m.array_distinct_strict([[1],[1]])

def test_array_same_length():
    assert m.array_same_length([1],[2]) and not m.array_same_length([1],[])

def test_array_prefix():
    assert m.array_prefix([1,2],[1])

def test_array_suffix():
    assert m.array_suffix([1,2],[2]) and m.array_suffix([1],[])

def test_array_adjacent():
    assert m.array_adjacent([1,2,3],lambda a,b:b==a+1)
