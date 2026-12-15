from pyweb.collections import LazyCollection
import pytest

def test_lazy_reduce():
    values=LazyCollection(iter(range(1,5)))
    assert values.reduce(lambda total,value:total+value,0)==10
    assert values.all()==[]
    assert LazyCollection([]).reduce(lambda a,b:a+b,7)==7
    with pytest.raises(TypeError):LazyCollection([1]).reduce(None,0)
