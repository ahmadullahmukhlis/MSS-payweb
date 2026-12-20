import pytest
from pyweb.locale_decimal_intake import parse_local_decimal

from decimal import Decimal

def test_ascii_grouping():
    assert parse_local_decimal('1,234.50') == Decimal('1234.50')

def test_arabext_digits():
    assert parse_local_decimal('۱۲۳٫۴۵', system='arabext', separator='٫', group='٬') == Decimal('123.45')

def test_arab_digits():
    assert parse_local_decimal('١٢', system='arab') == Decimal('12')

def test_negative():
    assert parse_local_decimal('-1.25') == Decimal('-1.25')

def test_bad_grouping():
    with pytest.raises(ValueError): parse_local_decimal('1,23')

def test_mixed_digits():
    with pytest.raises(ValueError): parse_local_decimal('1۲', system='arabext')

def test_exponent_rejected():
    with pytest.raises(ValueError): parse_local_decimal('1e2')

def test_scale_budget():
    with pytest.raises(ValueError): parse_local_decimal('1.23', max_places=1)

def test_digit_budget():
    with pytest.raises(ValueError): parse_local_decimal('123', max_digits=2, max_places=1)

def test_separator_collision():
    with pytest.raises(ValueError): parse_local_decimal('1', separator=',', group=',')
