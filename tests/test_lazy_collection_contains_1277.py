from pyweb.collections import LazyCollection

def test_lazy_contains_short_circuits():
    items=LazyCollection([1,2,3,4])
    assert items.contains(2)
    assert items.all()==[3,4]
    assert not LazyCollection([]).contains(1)
    assert LazyCollection([None]).contains(None)
