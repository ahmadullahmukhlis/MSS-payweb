import pytest
from itertools import repeat
from pyweb.collections import collect
from pyweb.collection_multiset_operations import bag_symmetric_difference

def test_generator_symmetric_difference():
    assert bag_symmetric_difference(iter([1,1,2]),iter([1,3,3]))==[1,2,3,3]

def test_collection_bag_operations():
    a=collect([1,1,2])
    assert a.bag_counts()=={1:2,2:1}
    assert a.bag_intersection(iter([1,3,3])).all()==[1]
    assert a.bag_union(iter([1,3,3])).all()==[1,1,2,3,3]
    assert a.bag_difference(iter([1,3,3])).all()==[1,2]
    assert a.bag_sum(iter([1,3,3])).all()==[1,1,1,2,3,3]
    assert a.bag_symmetric_difference(iter([1,3,3])).all()==[1,2,3,3]
    assert a.bag_equal(iter([2,1,1]))
    assert not a.bag_equal([1,2])
    assert a.bag_contains([1,1])
    assert not a.bag_contains([1,1,1])
    assert a.bag_disjoint([3])
    assert not a.bag_disjoint([2])
    assert a.bag_reconcile([1,3,3])=={"shortages":{3:2},"surpluses":{1:1,2:1},"matched":{1:1}}
    assert a.all()==[1,1,2]

def test_aggregate_input_budget_and_mapping_keys():
    a=collect([1,2])
    assert a.bag_union([3],maximum=3).all()==[1,2,3]
    with pytest.raises(ValueError):a.bag_union(repeat(3),maximum=4)
    with pytest.raises(ValueError):a.bag_counts(maximum=1)
    with pytest.raises(ValueError):a.bag_contains([],maximum=True)
    assert collect(["a"]).bag_sum({"a":10}).all()==["a","a"]
    assert collect([]).bag_counts(maximum=0)=={}
