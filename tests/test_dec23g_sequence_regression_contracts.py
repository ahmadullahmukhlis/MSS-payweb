import pytest
from pyweb.testing_sequence_assertion_contract import *

def test_assert_sequence_contiguous():
    assert assert_sequence_contiguous([3,5,7],3,step=2) is None

def test_assert_sequence_strict_order():
    assert assert_sequence_strict_order([1,2,3]) is None

def test_assert_sequence_occurrences():
    assert assert_sequence_occurrences([1,1,2],1,2) is None

def test_assert_sequence_exactly_one():
    assert assert_sequence_exactly_one([1,2],lambda x:x==1) is None

def test_assert_sequence_chunks():
    assert assert_sequence_chunks([[1,2],[3]],[1,2,3],maximum=2) is None

def test_assert_sequence_unique_by():
    assert assert_sequence_unique_by([{"id":1},{"id":2}],lambda r:r["id"]) is None

def test_assert_sequence_partition():
    assert assert_sequence_partition([1,2,3],[2],[1,3]) is None

def test_assert_sequence_interleaving():
    assert assert_sequence_interleaving([1,4,2,5,3],[1,2,3],[4,5]) is None

def test_assert_sequence_bounded():
    assert assert_sequence_bounded([1,2],minimum=1,maximum=2) is None

def test_assert_sequence_transition():
    assert assert_sequence_transition(["new","running","done"],{"new":["running"],"running":["done"]}) is None

def test_duplicate_strict_order():
    with pytest.raises(AssertionError): assert_sequence_strict_order([1,1])
def test_bad_chunk():
    with pytest.raises(AssertionError): assert_sequence_chunks([[1,2]],[1,2],maximum=1)
def test_illegal_transition():
    with pytest.raises(AssertionError): assert_sequence_transition(["done","new"],{})
def test_partition_duplicate():
    with pytest.raises(AssertionError): assert_sequence_partition([1,2],[1],[1,2])
