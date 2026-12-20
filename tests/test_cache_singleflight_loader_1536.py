import pytest
from pyweb.cache_singleflight_loader import SingleFlight
def test_loader():
    s=SingleFlight()
    assert s.load("a",lambda:3)==3
    assert s.load("a",lambda:4)==4
    def fail(): raise ValueError("failed")
    with pytest.raises(ValueError): s.load("a",fail)
    assert s.load("a",lambda:None) is None
    with pytest.raises(TypeError): s.load("a",None)
