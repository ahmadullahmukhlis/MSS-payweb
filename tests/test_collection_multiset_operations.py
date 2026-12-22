from pyweb.collection_multiset_operations import *

def test_bag_counts():
    assert bag_counts([1,1,2]) == {1:2,2:1}


def test_bag_intersection():
    assert bag_intersection([1,1,2],[1,3]) == [1]


def test_bag_union():
    assert bag_union([1,1],[1,2]) == [1,1,2]


def test_bag_difference():
    assert bag_difference([1,1,2],[1]) == [1,2]


def test_bag_sum():
    assert bag_sum([1],[1,2]) == [1,1,2]


def test_bag_equal():
    assert bag_equal([1,2,1],[2,1,1]) == True


def test_bag_contains():
    assert bag_contains([1,1],[1]) == True


def test_bag_disjoint():
    assert bag_disjoint([1],[2]) == True


def test_bag_symmetric_difference():
    assert bag_symmetric_difference([1,2],[2,3]) == [1,3]


def test_bag_duplicates():
    assert bag_duplicates([1,1,2]) == {1:2}
