from pyweb.collections import LazyCollection

def test_lazy_average_consumes_source():
    values=LazyCollection([{"amount":2},{"amount":4},{"amount":6}])
    assert values.average("amount")==4
    assert values.all()==[]
    assert LazyCollection([]).average() is None
    assert LazyCollection([1,2]).average()==1.5
