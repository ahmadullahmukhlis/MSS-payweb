from pyweb.locale_decimal_intake import *
import pytest
from decimal import Decimal

def test_local_decimal_range():
    assert local_decimal_range("1,200.50",0,2000)==Decimal("1200.50")

def test_local_decimal_minor():
    assert local_decimal_minor("12.34")==1234

def test_local_decimal_integer():
    assert local_decimal_integer("1,200")==1200

def test_local_decimal_optional():
    assert local_decimal_optional("") is None

def test_local_decimal_batch():
    assert local_decimal_batch(["1","2.5"])==(Decimal(1),Decimal("2.5"))

def test_local_decimal_total():
    assert local_decimal_total(["0.1","0.2"])==Decimal("0.3")

def test_local_decimal_fields():
    assert local_decimal_fields({"amount":"2.5"},["amount"])=={"amount":Decimal("2.5")}

def test_local_decimal_field_ranges():
    assert local_decimal_field_ranges({"amount":"2"},{"amount":(0,3)})=={"amount":Decimal(2)}

def test_local_decimal_canonical():
    assert local_decimal_canonical("1,200.50")=="1200.50"

def test_local_decimal_compare():
    assert local_decimal_compare("1.5","1.50")==0
