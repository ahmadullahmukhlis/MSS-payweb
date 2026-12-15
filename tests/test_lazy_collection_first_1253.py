from pyweb.collections import LazyCollection

def test_first_short_circuits():
    items=LazyCollection(iter([1,2,3,4]))
    assert items.first(lambda x:x>1)==2
    assert items.first()==3
    assert LazyCollection([]).first(default="missing")=="missing"
    assert LazyCollection([None]).first(default="missing") is None
