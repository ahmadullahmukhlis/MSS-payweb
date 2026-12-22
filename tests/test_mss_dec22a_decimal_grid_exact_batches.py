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
