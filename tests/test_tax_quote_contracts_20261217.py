import pytest
from pyweb import billing_tax_quote_adapter as m
def lines():return [m.TaxLine("a",100,"standard"),m.TaxLine("b",200,"standard")]
def quote():return m.quote_tax(lambda *a:{"a":10,"b":20},"usd",lines(),jurisdiction="test")

def test_validate_quote():
    assert m.validate_quote(quote())["total_minor"]==330

def test_line_totals():
    assert m.line_totals(quote(),lines())=={"a":110,"b":220}

def test_effective_tax_rate():
    from fractions import Fraction
    assert m.effective_tax_rate(quote())==Fraction(1,10)

def test_tax_free_lines():
    assert m.tax_free_lines(quote())==()

def test_taxed_lines():
    assert m.taxed_lines(quote())==("a","b")

def test_tax_difference():
    assert m.tax_difference(quote(),quote())==0

def test_line_tax_difference():
    assert m.line_tax_difference(quote(),quote())=={"a":0,"b":0}

def test_require_tax_budget():
    with pytest.raises(ValueError):
        m.require_tax_budget(quote(),29)

def test_tax_report():
    assert m.tax_report(quote(),lines())["line_totals"]["a"]==110

def test_quote_checked_tax():
    assert m.quote_checked_tax(lambda *a:{"a":10,"b":20},"usd",lines(),jurisdiction="test",maximum_tax=30)["tax_minor"]==30
