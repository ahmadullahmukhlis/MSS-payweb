import pytest
from pyweb import billing_currency_conversion_quote as m
from decimal import Decimal

def test_validate_rate():
    with pytest.raises(ValueError):
        m.validate_rate("oops")

def test_exact_target_minor():
    assert m.exact_target_minor(123,"1.5",source_digits=2,target_digits=2)==Decimal("184.5")

def test_rounding_residual():
    assert m.rounding_residual(1,"1.5",source_digits=0,target_digits=0)==Decimal("-0.5")

def test_conversion_quote():
    assert m.conversion_quote(10,"2",source_digits=2,target_digits=2)["target_minor"]==20

def test_verify_quote():
    assert not m.verify_quote({"source_minor":10,"target_minor":21,"rate":"2","source_digits":2,"target_digits":2})

def test_convert_batch():
    assert m.convert_batch([1,2],"2",source_digits=0,target_digits=0)==(2,4)

def test_batch_conversion_report():
    assert m.batch_conversion_report([1,1],"0.5",source_digits=0,target_digits=0)["rounding_difference"]==-1

def test_compare_quotes():
    a=m.conversion_quote(10,"1",source_digits=0,target_digits=0);b=m.conversion_quote(10,"2",source_digits=0,target_digits=0);assert m.compare_quotes(a,b)==10

def test_require_target():
    q=m.conversion_quote(10,"1",source_digits=0,target_digits=0);assert m.require_target(q,10)==q

def test_quote_difference():
    q=m.conversion_quote(10,"1",source_digits=0,target_digits=0);assert m.quote_difference(q,9)==-1
