from pyweb import validation_decimal_grid as m
from fractions import Fraction
import pytest
p=dict(minimum=0,maximum=10,step=2)

def test_grid_first():
    assert m.grid_first(**p)==0

def test_grid_last():
    assert m.grid_last(**p)==10

def test_grid_contains_all():
    assert m.grid_contains_all([2,4],**p)

def test_grid_valid_indices():
    assert m.grid_valid_indices([1,2,3],**p)==(1,)

def test_grid_clamp_nearest():
    assert m.grid_clamp_nearest(11,**p)==10

def test_grid_position():
    assert m.grid_position(6,**p)==3

def test_grid_at_position():
    assert m.grid_at_position(2,**p)==4

def test_grid_next():
    assert m.grid_next(10,**p) is None

def test_grid_previous():
    assert m.grid_previous(4,**p)==2

def test_grid_batch_report():
    assert m.grid_batch_report([1,2],**p)=={'count':2,'invalid':(0,),'valid':1}
