import pytest
from pyweb.collections import collect

def test_spread_and_pad():
    assert collect([(1,2),(3,4)]).map_spread(lambda a,b:a+b).all()==[3,7]
    assert collect([1,2]).pad(4,0).all()==[1,2,0,0]
    assert collect([1,2]).pad(-4,0).all()==[0,0,1,2]
    assert collect([1,2]).pad(1).all()==[1,2]
    with pytest.raises(TypeError):collect([1]).map_spread(sum)
    with pytest.raises(ValueError):collect([]).pad(True)
