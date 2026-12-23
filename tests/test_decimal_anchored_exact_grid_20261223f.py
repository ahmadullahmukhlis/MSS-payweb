from decimal import Decimal, localcontext
import pytest
from pyweb import validation_decimal_grid as m

def test_parameters():
    with pytest.raises(ValueError):
        m.exact_grid_parameters("1e9999",1)
def test_index():
    assert m.anchored_grid_index("0.35","0.1",origin="0.05")==3
def test_value():
    with localcontext() as ctx:
        ctx.prec=2
        assert m.anchored_grid_value(12345,"0.01",origin="0.001")==Decimal("123.451")
def test_floor():
    assert m.anchored_grid_floor("-0.12","0.1",origin="0.05")==Decimal("-0.15")
def test_ceiling():
    assert m.anchored_grid_ceiling("-0.12","0.1",origin="0.05")==Decimal("-0.05")
def test_round():
    assert m.anchored_grid_round("0.15","0.1",ties="even")==Decimal("0.2")
    assert m.anchored_grid_round("0.15","0.1",ties="down")==Decimal("0.1")
def test_interval():
    assert m.anchored_grid_interval("0.01","0.02","0.1") is None
def test_count():
    assert m.anchored_grid_count(0,1,"0.25")==5
def test_values():
    assert m.anchored_grid_values(0,1,"0.5")==tuple(map(Decimal,("0","0.5","1")))
    with pytest.raises(ValueError):
        m.anchored_grid_values(0,100,1,limit=2)
def test_validate():
    assert m.anchored_grid_validate("0.25","0.1",origin="0.05",maximum="0.3")
    assert not m.anchored_grid_validate("0.26","0.1",origin="0.05")
