from pyweb.collections import LazyCollection

def test_lazy_concat_does_not_consume_tail_early():
    consumed=[]
    def tail():
        consumed.append(True)
        yield 3
    values=LazyCollection([1,2]).concat(tail())
    assert consumed==[]
    assert values.take(2).all()==[1,2]
    assert consumed==[]
    assert values.all()==[3]
    assert consumed==[True]
