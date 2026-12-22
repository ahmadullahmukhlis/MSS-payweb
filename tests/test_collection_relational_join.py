import pytest
from pyweb import collection_relational_join as joins

A, B, C, D, E = ({"id": 1}, {"id": 2}, {"id": 1, "x": 1}, {"id": 1, "x": 2}, {"id": 3})
L, R = [A, B], [C, D, E]

def test_index_many():
    assert joins.index_many(L, 'id') == {1: [A], 2: [B]}

def test_inner_join():
    assert joins.inner_join(L, R, 'id') == [(A, C), (A, D)]

def test_left_join():
    assert joins.left_join(L, R, 'id') == [(A, C), (A, D), (B, None)]

def test_right_join():
    assert joins.right_join(L, R, 'id') == [(A, C), (A, D), (None, E)]

def test_full_join():
    assert joins.full_join(L, R, 'id') == [(A, C), (A, D), (B, None), (None, E)]

def test_semi_join():
    assert joins.semi_join(L, R, 'id') == [A]

def test_anti_join():
    assert joins.anti_join(L, R, 'id') == [B]

def test_cross_join():
    assert joins.cross_join(L, [E]) == [(A, E), (B, E)]

def test_unique_index():
    assert joins.unique_index(L, 'id') == {1: A, 2: B}

def test_join_cardinality():
    assert joins.join_cardinality(L, R, 'id') == 2

def test_duplicate_unique_key():
    with pytest.raises(ValueError):
        joins.unique_index(R, "id")
