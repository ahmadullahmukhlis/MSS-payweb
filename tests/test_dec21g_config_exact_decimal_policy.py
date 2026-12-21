from decimal import Decimal
from pyweb.config_decimal_values import bounded_decimal, decimal_fixed, decimal_config_text, decimal_config_units, decimal_from_units, decimal_percentage, decimal_ratio, decimal_config_fields, decimal_config_sum, decimal_step

def test_bounded_decimal():
    assert bounded_decimal('1.25')==Decimal('1.25')


def test_decimal_fixed():
    assert decimal_fixed('1.2',2)==Decimal('1.20')


def test_decimal_config_text():
    assert decimal_config_text('1',2)=='1.00'


def test_decimal_config_units():
    assert decimal_config_units('1.25',2)==125


def test_decimal_from_units():
    assert str(decimal_from_units(125,2))=='1.25'


def test_decimal_percentage():
    assert decimal_percentage('12.5')==Decimal('0.125')


def test_decimal_ratio():
    assert decimal_ratio('1','4')==Decimal('.25')


def test_decimal_config_fields():
    assert decimal_config_fields({'rate':'0.2'},{'rate':{'minimum':0}})=={'rate':Decimal('0.2')}


def test_decimal_config_sum():
    assert decimal_config_sum(['1.01','2.02'],2)==Decimal('3.03')


def test_decimal_step():
    assert decimal_step('0.3','0.1')
