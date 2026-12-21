from decimal import Decimal, ROUND_HALF_UP, localcontext
import pytest
from pyweb.validation_decimal_precision import (
    require_precision, precision_bounds, precision_report, quantize_precision,
    format_fixed, to_minor_units, from_minor_units, compare_fixed,
    precision_batch, sum_fixed,
)


def test_require_precision():
    assert require_precision('12.34',precision=4,scale=2)==Decimal('12.34')
    with pytest.raises(ValueError):
        require_precision('123.45',precision=4,scale=2)


def test_precision_bounds():
    assert precision_bounds(precision=4,scale=2)==(Decimal('-99.99'),Decimal('99.99'))


def test_precision_report():
    assert precision_report('12.345',precision=4,scale=2)=={'integer_digits':2,'fractional_digits':3,'valid':False}


def test_quantize_precision():
    assert quantize_precision('1.235',precision=4,scale=2,rounding=ROUND_HALF_UP)==Decimal('1.24')
    with pytest.raises(ValueError):
        quantize_precision('1.235',precision=4,scale=2)
    with pytest.raises(ValueError):
        quantize_precision('99.999',precision=4,scale=2,rounding=ROUND_HALF_UP)


def test_format_fixed():
    assert format_fixed('1',precision=4,scale=2)=='1.00'


def test_to_minor_units():
    assert to_minor_units('-1.23',precision=4,scale=2)==-123


def test_from_minor_units():
    assert str(from_minor_units(123,precision=4,scale=2))=='1.23'
    with pytest.raises(ValueError):
        from_minor_units(10000,precision=4,scale=2)


def test_compare_fixed():
    assert compare_fixed('1.0','1.00',precision=4,scale=2)==0


def test_precision_batch():
    assert precision_batch(['1','2'],precision=4,scale=2)==(Decimal('1.00'),Decimal('2.00'))


def test_sum_fixed():
    with localcontext() as context:
        context.prec=2
        assert sum_fixed(['10.01','20.02'],precision=4,scale=2)==Decimal('30.03')
    with pytest.raises(ValueError):
        sum_fixed(['99.99','0.01'],precision=4,scale=2)
