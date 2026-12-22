from pyweb.testing_sequence_assertion_contract import *

def test_assert_sequence_equal():
    assert assert_sequence_equal([1,2],[1,2]) == None


def test_assert_sequence_prefix():
    assert assert_sequence_prefix([1,2,3],[1,2]) == None


def test_assert_sequence_suffix():
    assert assert_sequence_suffix([1,2,3],[2,3]) == None


def test_assert_sequence_subsequence():
    assert assert_sequence_subsequence([1,2,3],[1,3]) == None


def test_assert_sequence_multiset():
    assert assert_sequence_multiset([1,2,1],[2,1,1]) == None


def test_assert_sequence_distinct():
    assert assert_sequence_distinct([1,2]) == None


def test_assert_sequence_length():
    assert assert_sequence_length([1,2],2) == None


def test_assert_sequence_ordered():
    assert assert_sequence_ordered([3,2,1],reverse=True) == None


def test_assert_sequence_all():
    assert assert_sequence_all([2,4],lambda x:x%2==0) == None


def test_assert_sequence_disjoint():
    assert assert_sequence_disjoint([1,2],[3]) == None
