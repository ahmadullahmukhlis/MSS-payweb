from pyweb.collections import LazyCollection

def test_lazy_count_consumes_remaining_items():
    values=LazyCollection(iter(range(10)))
    assert values.take(3).all()==[0,1,2]
    assert values.count()==7
    assert values.count()==0
