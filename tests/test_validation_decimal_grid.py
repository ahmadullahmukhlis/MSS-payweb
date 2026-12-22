from pyweb.validation_decimal_grid import *

def test_grid_floor():
    assert grid_floor('1.7','0.5') == Decimal('1.5')


def test_grid_ceiling():
    assert grid_ceiling('1.7','0.5') == Decimal('2.0')


def test_grid_nearest():
    assert grid_nearest('1.7','0.5') == Decimal('1.5')


def test_grid_aligned():
    assert grid_aligned('1.5','0.5') == True


def test_grid_remainder():
    assert grid_remainder('-1.7','0.5') == Decimal('0.3')


def test_grid_distance():
    assert grid_distance('1.7','0.5') == Decimal('0.2')


def test_grid_index():
    assert grid_index('1.5','0.5') == 3


def test_grid_value():
    assert grid_value(3,'0.5') == Decimal('1.5')


def test_grid_bounds():
    assert grid_bounds('1.7','0.5') == (Decimal('1.5'),Decimal('2'))


def test_grid_next():
    assert grid_next('1.5','0.5') == Decimal('2')
