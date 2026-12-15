from pyweb.collections import LazyCollection
import pytest

def test_lazy_conditional_chunks():
    result=LazyCollection([1,1,2,2,2,3]).chunk_while(lambda item,last:item==last,max_size=2)
    assert [group.all() for group in result]==[[1,1],[2,2],[2],[3]]
    assert LazyCollection([]).chunk_while(lambda a,b:True).all()==[]
    with pytest.raises(ValueError):LazyCollection([1]).chunk_while(lambda a,b:True,max_size=0)
