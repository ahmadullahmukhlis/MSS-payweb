import pytest
from pyweb.validation_decimal_grid import on_grid

def run(value, **kwargs):
    opts = dict(minimum="0.1", maximum="0.9", step="0.2")
    opts.update(kwargs)
    return on_grid(value, **opts)

def test_lower_boundary():
    assert run('0.1')

def test_upper_boundary():
    assert run('0.9')

def test_off_grid():
    assert not run('0.2')

def test_below_minimum():
    assert not run('-0.1')

def test_above_maximum():
    assert not run('1.1')

def test_explicit_anchor():
    assert run('0.2', anchor='0')

def test_zero_step():
    with pytest.raises(ValueError): run('0.3', step='0')

def test_reversed_limits():
    with pytest.raises(ValueError): run('0.3', minimum='2')

def test_float_rejection():
    with pytest.raises(ValueError): run(0.3)

def test_precision_budget():
    with pytest.raises(ValueError): run('1e999')
