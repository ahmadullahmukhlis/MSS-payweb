from pyweb.collections import LazyCollection
import pytest

def test_lazy_predicates_short_circuit():
    values=LazyCollection([1,2,3])
    assert values.some(lambda x:x==2)
    assert values.all()==[3]
    values=LazyCollection([1,2,3])
    assert not values.every(lambda x:x<2)
    assert values.all()==[3]
    assert LazyCollection([]).every(bool)
    assert not LazyCollection([]).some(bool)
    with pytest.raises(TypeError):LazyCollection([]).some(None)
