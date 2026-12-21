from fractions import Fraction
from pyweb.validation_decimal_grid import grid_points,grid_index,grid_floor,grid_ceil,grid_nearest,grid_distance,grid_count,grid_value,grid_invalid_indices,require_grid

def test_grid_points():
    assert grid_points(minimum='0.1',maximum='1',step='0.3')==(Fraction(1,10),Fraction(4,10),Fraction(7,10),Fraction(1))

def test_grid_index():
    assert grid_index('1.4',anchor='0.2',step='0.3')==4

def test_grid_floor():
    assert grid_floor('-0.1',step='0.5')==Fraction(-1,2)

def test_grid_ceil():
    assert grid_ceil('0.1',step='0.5')==Fraction(1,2)

def test_grid_nearest():
    assert grid_nearest('0.25',step='0.5',ties='upper')==Fraction(1,2)

def test_grid_distance():
    assert grid_distance('0.2',step='0.5')==Fraction(1,5)

def test_grid_count():
    assert grid_count(minimum=0,maximum=10,step=2)==6

def test_grid_value():
    assert grid_value(-2,anchor='0.5',step='0.25')==0

def test_grid_invalid_indices():
    assert grid_invalid_indices([0,1,2],minimum=0,maximum=2,step=2)==(1,)

def test_require_grid():
    assert require_grid('0.6',minimum=0,maximum=1,step='0.2')==Fraction(3,5)
