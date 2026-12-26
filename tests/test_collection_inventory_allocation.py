import pytest
from pyweb.collection_multiset_operations import bag_allocate_requests

def test_partial_allocation():
    stock = {"a":5,"b":2}
    result = bag_allocate_requests(stock,[("first",{"a":3}),("second",{"a":4,"b":1})])
    assert result["allocations"]["first"]["complete"]
    assert result["allocations"]["second"]["fulfilled"] == {"a":2,"b":1}
    assert result["allocations"]["second"]["unfilled"] == {"a":2}
    assert result["remaining"] == {"b":1}
    assert result["requested_total"] == 8
    assert result["allocated_total"] == 6
    assert stock == {"a":5,"b":2}

def test_whole_request_policy():
    result = bag_allocate_requests({"a":3},[("large",{"a":5}),("small",{"a":2})],all_or_nothing=True)
    assert not result["allocations"]["large"]["fulfilled"]
    assert result["allocations"]["small"]["complete"]
    assert result["remaining"] == {"a":1}

@pytest.mark.parametrize("requests", [[("a",{"x":1}),("a",{"x":1})],[("a",{})],[("a",{"x":True})]])
def test_invalid_requests(requests):
    with pytest.raises(ValueError):
        bag_allocate_requests({"x":2},requests)
