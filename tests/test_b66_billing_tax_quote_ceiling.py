
import pytest
from pyweb.billing_tax_quote_adapter import TaxLine
from pyweb.billing_tax_quote_ceiling import capped_tax_quote
def run(tax=10,**kw):
    return capped_tax_quote(lambda *a:{"a":tax},"USD",[TaxLine("a",100,"x")],jurisdiction="x",maximum_tax_bps=1000,**kw)
def test_tax_exact(): assert run(maximum_tax_minor=10)["tax_minor"]==10
def test_tax_exceeded():
    with pytest.raises(ValueError): run(maximum_tax_minor=9)
def test_zero_tax_budget(): assert run(tax=0,maximum_tax_minor=0)["tax_minor"]==0
@pytest.mark.parametrize("cap", [True,-1,10**15+1,1.5])
def test_invalid_tax_budget(cap):
    with pytest.raises(ValueError): run(maximum_tax_minor=cap)
def test_multiple_lines():
    with pytest.raises(ValueError):
        capped_tax_quote(lambda *a:{"a":10,"b":10},"USD",[TaxLine("a",100,"x"),TaxLine("b",100,"x")],jurisdiction="x",maximum_tax_bps=1000,maximum_tax_minor=19)
def test_total_before_provider():
    def never(*args): raise AssertionError("provider called")
    with pytest.raises(ValueError):
        capped_tax_quote(never,"USD",[TaxLine("a",100,"x")],jurisdiction="x",maximum_tax_bps=1000,maximum_total_minor=99)
def test_total_exact(): assert run(maximum_total_minor=110,maximum_tax_minor=10)["total_minor"]==110
