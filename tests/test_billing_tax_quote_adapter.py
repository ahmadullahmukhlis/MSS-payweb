import pytest
from pyweb.billing_tax_quote_adapter import TaxLine,quote_tax

def test_quote():
    lines=[TaxLine("a",100,"standard"),TaxLine("b",200,"standard")]
    result=quote_tax(lambda c,l,j:{"a":10,"b":20},"usd",lines,jurisdiction="test")
    assert result["total_minor"]==330
    with pytest.raises(ValueError):quote_tax(lambda *a:{"a":10},"USD",lines,jurisdiction="test")
