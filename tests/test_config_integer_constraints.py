import pytest
from pyweb.config_integer_constraints import *

def test_value():
    assert integer_value("-12")==-12
    with pytest.raises(ValueError): integer_value(True)
def test_bounds():
    assert integer_bounds("3",1,4)==3
    with pytest.raises(ValueError): integer_bounds(5,1,4)
def test_step():
    assert integer_step(7,3,origin=1)==7
    with pytest.raises(ValueError): integer_step(8,3,origin=1)
def test_clamp(): assert integer_clamp(8,1,4)==4
def test_floor(): assert integer_floor(-1,3)==-3
def test_ceil(): assert integer_ceil(-1,3)==0
def test_choices(): assert integer_choices("2",[1,2])==2
def test_fields(): assert integer_fields({"a":"3"},{"a":1,"b":2})=={"a":3,"b":2}
def test_product():
    assert integer_product(2,3)==6
    with pytest.raises(ValueError): integer_product(MAX,2)
def test_count(): assert integer_grid_count(-2,5,3)==3
