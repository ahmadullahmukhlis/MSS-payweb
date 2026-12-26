import pytest
from decimal import Decimal
from pyweb.config_fixed_point_values import FixedPoint
def f(): return FixedPoint(2)
def test_units():
    assert f().units("-1.25")==-125
    with pytest.raises(ValueError): f().units("1.234")
def test_value(): assert f().value(125)==Decimal("1.25")
def test_format(): assert f().format("1.2")=="1.20"
def test_add(): assert f().add("0.1","0.2")==Decimal("0.3")
def test_subtract(): assert f().subtract("1.1","0.2")==Decimal("0.9")
def test_compare(): assert f().compare("1.1","1.2")==-1
def test_bounds():
    assert f().bounds("1.2",1,2)==Decimal("1.2")
    with pytest.raises(ValueError): f().bounds(3,1,2)
def test_clamp(): assert f().clamp(3,1,2)==2
def test_sum(): assert f().sum(["0.1","0.2"])==Decimal("0.3")
def test_fields(): assert f().fields({"a":"1.25"})=={"a":Decimal("1.25")}
