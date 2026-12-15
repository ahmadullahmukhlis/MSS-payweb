import pytest
from pyweb.collections import LazyCollection
def test_lazy_enumeration():
    seen=[]
    def source():
        for i in range(5):
            seen.append(i)
            yield i
    stream=LazyCollection(source()).enumerate(10).take(2)
    assert seen==[]
    assert stream.all()==[(10,0),(11,1)]
    assert seen==[0,1]
    with pytest.raises(ValueError):LazyCollection([]).enumerate(True)
