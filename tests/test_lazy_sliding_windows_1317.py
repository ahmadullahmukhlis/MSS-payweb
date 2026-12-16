import pytest
from pyweb.collections import LazyCollection

def test_lazy_sliding_windows():
    values=LazyCollection(range(7))
    assert [w.all() for w in values.sliding(3,2)]==[[0,1,2],[2,3,4],[4,5,6]]
    assert LazyCollection([1]).sliding(2).all()==[]
    assert [w.all() for w in LazyCollection(range(8)).sliding(2,3)]==[[0,1],[3,4],[6,7]]
    with pytest.raises(ValueError):LazyCollection([]).sliding(0)
