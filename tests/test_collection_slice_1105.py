from pyweb.collections import collect
import pytest

def test_slice_signed_offsets_and_bounds():
    c=collect([1,2,3,4])
    assert c.slice(-2,1).all()==[3]
    assert c.slice(-100,2).all()==[1,2]
    assert c.slice(2).all()==[3,4]
    assert c.slice(100).all()==[]
    assert c.slice(0,0).all()==[]
    with pytest.raises(ValueError):c.slice(True)
    with pytest.raises(ValueError):c.slice(0,-1)
