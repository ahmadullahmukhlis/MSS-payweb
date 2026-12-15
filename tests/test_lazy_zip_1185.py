import pytest
from pyweb.collections import LazyCollection

def test_lazy_zip():
    consumed=[]
    def source():
        for item in (1,2,3):
            consumed.append(item)
            yield item
    pairs=LazyCollection(source()).zip(["a","b","c"])
    assert consumed==[]
    assert pairs.take(2).all()==[(1,"a"),(2,"b")]
    assert consumed==[1,2]
    with pytest.raises(ValueError):LazyCollection([1,2]).zip(["a"],strict=True).all()
