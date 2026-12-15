import pytest
from pyweb.collections import collect

def test_cross_join_order_and_budget():
    assert collect([1,2]).cross_join(["a","b"]).all()==[(1,"a"),(1,"b"),(2,"a"),(2,"b")]
    assert collect([1]).cross_join([]).all()==[]
    with pytest.raises(ValueError):collect([1,2]).cross_join([3,4],max_items=3)
