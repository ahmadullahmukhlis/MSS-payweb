import pytest
from pyweb.attribute_casts import bounded_integer

@pytest.mark.parametrize("bounds",[(True,5),(0,5.0),(5,1)])
def test_bounds(bounds):
    with pytest.raises(ValueError):bounded_integer(3,*bounds)

def test_in_range():
    assert bounded_integer("3",0,5)==3
