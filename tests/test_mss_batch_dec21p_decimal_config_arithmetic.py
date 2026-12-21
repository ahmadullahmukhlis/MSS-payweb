from pyweb import config_decimal_values as m
from decimal import Decimal
import pytest

def test_decimal_config_difference():
    assert m.decimal_config_difference('2.00','0.25',2)==Decimal('1.75')

def test_decimal_config_product():
    assert m.decimal_config_product('1.25',3,2)==Decimal('3.75')

def test_decimal_config_split():
    assert m.decimal_config_split('0.05',2,2)==(Decimal('0.03'),Decimal('0.02'))

def test_decimal_config_min():
    assert m.decimal_config_min(['1.2','1.1'])==Decimal('1.1')

def test_decimal_config_max():
    assert m.decimal_config_max(['1.2','1.1'])==Decimal('1.2')

def test_decimal_config_clamp():
    assert m.decimal_config_clamp('2','0','1.5')==Decimal('1.5')

def test_decimal_config_mean_ratio():
    assert m.decimal_config_mean_ratio(['1','2'])==Decimal('1.5')

def test_decimal_config_compare():
    assert m.decimal_config_compare('1.00','1')==0

def test_decimal_config_absolute():
    assert m.decimal_config_absolute('-1.2')==Decimal('1.2')

def test_decimal_config_require_scale():
    assert m.decimal_config_require_scale('1.00',2)==Decimal('1.00')

def test_invalid():
    with pytest.raises(ValueError): m.decimal_config_require_scale('1.1',2)
    with pytest.raises(ValueError): m.decimal_config_split('1',0,2)
