import pytest
from pyweb.collections import LazyCollection

def test_streaming_reduce():
    assert LazyCollection(iter([1,2,3,4])).group_reduce(lambda n:n%2,lambda total,n:total+n,lambda:0)=={1:4,0:6}

def test_item_limit():
    with pytest.raises(ValueError):
        LazyCollection(range(5)).group_reduce(lambda n:0,lambda a,b:a+b,lambda:0,max_items=2)

def test_group_limit():
    with pytest.raises(ValueError):
        LazyCollection(range(3)).group_reduce(None,lambda a,b:a+b,lambda:0,max_groups=2)
