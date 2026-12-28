from pyweb import validation_decimal_grid as m
from fractions import Fraction
import pytest
p={'minimum':'0','maximum':'1','step':'0.2'}

def test_grid_slice():
    assert m.grid_slice(1,3,**p)==(Fraction(1,5),Fraction(2,5))

def test_grid_page():
    assert m.grid_page(2,size=2,**p)['values']==(Fraction(2,5),Fraction(3,5))

def test_grid_snap_batch():
    assert m.grid_snap_batch(['0.1','0.9'],**p)==(0,Fraction(4,5))

def test_grid_snap_report():
    assert m.grid_snap_report(['0.1'],**p)[0]['delta']==Fraction(-1,10)

def test_grid_require_distinct():
    assert m.grid_require_distinct(['0.2','0.4'],**p)==(Fraction(1,5),Fraction(2,5))

def test_grid_missing_positions():
    assert m.grid_missing_positions(['0','1'],**p)==(1,2,3,4)

def test_grid_require_contiguous():
    assert m.grid_require_contiguous(['0.2','0.4'],**p)==(Fraction(1,5),Fraction(2,5))

def test_grid_fraction_document():
    assert m.grid_fraction_document('0.2')=={'numerator':1,'denominator':5}

def test_grid_coverage_report():
    assert m.grid_coverage_report(['0','1'],**p)['coverage']==Fraction(1,3)

def test_grid_require_sum():
    assert m.grid_require_sum(['0.2','0.4'],'0.6',**p)==(Fraction(1,5),Fraction(2,5))

def test_duplicate_decimal():
    with pytest.raises(ValueError): m.grid_require_distinct(['0.2','0.20'],**p)


def test_grid_coverage_nonzero_anchor():
    policy=dict(minimum="0.1",maximum="0.9",step="0.2")
    assert m.grid_coverage_report(["0.1","0.5"],**policy)=={
        "total":5,"present":2,"coverage":Fraction(2,5)}
    assert m.grid_position("0.5",**policy)==2
    assert m.grid_next("0.9",**policy) is None
    assert m.grid_invalid_indices(["0.1","0.2"],**policy)==(1,)
    assert m.on_grid("0.5",**policy)

def test_grid_coverage_empty_and_invalid():
    empty=dict(minimum="0.1",maximum="0.2",step=1,anchor=0)
    assert m.grid_coverage_report([],**empty)=={"total":0,"present":0,"coverage":None}
    for values in (["0.2","0.20"],["0.1"],["2"]):
        with pytest.raises(ValueError):m.grid_coverage_report(values,**p)

def test_grid_coverage_large_inventory_without_enumeration():
    policy=dict(minimum=0,maximum=1000000,step=1)
    assert m.grid_coverage_report([0,1000000],**policy)["coverage"]==Fraction(2,1000001)
    with pytest.raises(ValueError):m.grid_missing_positions([0],**policy)
