import pytest
from pyweb.cache_singleflight_loader import SingleFlight

def test_recursive_load():
    flight=SingleFlight()
    with pytest.raises(RuntimeError,match="Cyclic single-flight dependency"):flight.load("x",lambda:flight.load("x",lambda:1))
    assert flight.load("x",lambda:2)==2
    async def loader():return 3
    with pytest.raises(TypeError):flight.load("x",loader)
