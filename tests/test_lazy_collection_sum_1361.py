from pyweb.collections import LazyCollection

def test_lazy_sum_with_nested_selector():
    items=LazyCollection([{"price":2},{"price":3}])
    assert items.sum("price")==5
    assert items.all()==[]
    assert LazyCollection([]).sum()==0
    assert LazyCollection([1,2,3]).sum()==6
