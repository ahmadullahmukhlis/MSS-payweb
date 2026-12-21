from decimal import Decimal
from pyweb.validation_decimal_precision import add_fixed, subtract_fixed, multiply_fixed, divide_fixed_exact, allocate_fixed, fixed_range, require_fixed_range, fixed_fields, fixed_rule, fixed_minor_total

def test_add_fixed():
    assert add_fixed('1.20','2.30',precision=5,scale=2)==Decimal('3.50')


def test_subtract_fixed():
    assert subtract_fixed('2.30','1.20',precision=5,scale=2)==Decimal('1.10')


def test_multiply_fixed():
    assert multiply_fixed('1.25',2,precision=5,scale=2)==Decimal('2.50')


def test_divide_fixed_exact():
    assert divide_fixed_exact('2.50',2,precision=5,scale=2)==Decimal('1.25')


def test_allocate_fixed():
    assert allocate_fixed('1.00',3,precision=5,scale=2)==(Decimal('.34'),Decimal('.33'),Decimal('.33'))


def test_fixed_range():
    assert fixed_range('1','0','2',precision=5,scale=2)


def test_require_fixed_range():
    assert require_fixed_range('1','0','2',precision=5,scale=2)==Decimal('1')


def test_fixed_fields():
    assert fixed_fields({'amount':'1.20'},{'amount':{'precision':5,'scale':2}})['amount']==Decimal('1.20')


def test_fixed_rule():
    assert not fixed_rule(precision=3,scale=2)('100')


def test_fixed_minor_total():
    assert fixed_minor_total(['1.01','2.02'],precision=5,scale=2)==303
