import pytest
from pyweb.collections import collect

def test_reduce_spread():
    assert collect([1,2,3]).reduce_spread(lambda total,count,item:(total+item,count+1),0,0)==(6,3)
    assert collect([]).reduce_spread(lambda *args:None,0,1)==(0,1)
    with pytest.raises(ValueError):collect([1]).reduce_spread(lambda total,item:1,0)
    with pytest.raises(ValueError):collect([]).reduce_spread(lambda item:item)
