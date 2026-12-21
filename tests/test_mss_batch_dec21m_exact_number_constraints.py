from pyweb import validation_numeric as m
import pytest

def test_equal_to():
    assert m.equal_to('1.00',1)

def test_not_equal_to():
    assert m.not_equal_to('1.01',1)

def test_half_open_interval():
    assert m.half_open_interval(1,1,2) and not m.half_open_interval(2,1,2)

def test_one_of_numbers():
    assert m.one_of_numbers('1.0',[1,2])

def test_not_one_of_numbers():
    assert m.not_one_of_numbers(3,[1,2])

def test_absolute_at_most():
    assert m.absolute_at_most('-2.1','2.1')

def test_absolute_at_least():
    assert m.absolute_at_least('-2.1',2)

def test_same_sign():
    assert m.same_sign('-1','-2') and not m.same_sign(0,1)

def test_precision_and_scale():
    assert m.precision_and_scale('99.99',4,2) and not m.precision_and_scale('100.00',4,2)

def test_bounded_exact_number():
    assert m.bounded_exact_number('1.23')==m.number('1.23')
