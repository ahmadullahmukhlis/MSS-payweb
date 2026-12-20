import pytest
from pyweb.billing_provider_price_catalog import PriceCatalog
from pyweb.billing_provider_price_expectations import PriceExpectation,checked_prices
class Catalog(PriceCatalog):
    def __init__(self): self.calls=[]
    def inspect(self,plan):
        self.calls.append(plan)
        return dict(plan=plan,currency="usd",amount_minor=100,interval="month")
P=PriceExpectation("usd",100,"month")
def test_order():
    c=Catalog()
    assert list(checked_prices(c,["b","a"],{"a":P,"b":P}))==["b","a"] and c.calls==["b","a"]
def test_generator(): assert list(checked_prices(Catalog(),iter(["a"]),{"a":P}))==["a"]
def test_duplicate():
    with pytest.raises(ValueError): checked_prices(Catalog(),["a","a"],{"a":P})
def test_empty():
    with pytest.raises(ValueError): checked_prices(Catalog(),[],{"a":P})
def test_bare_string():
    with pytest.raises(ValueError): checked_prices(Catalog(),"a",{"a":P})
def test_budget():
    with pytest.raises(ValueError): checked_prices(Catalog(),["a","b"],{"a":P,"b":P},maximum=1)
def test_missing_preflight():
    c=Catalog()
    with pytest.raises(ValueError): checked_prices(c,["a","b"],{"a":P})
    assert c.calls==[]
def test_invalid_preflight():
    c=Catalog()
    with pytest.raises(ValueError): checked_prices(c,["a","b"],{"a":P,"b":PriceExpectation("usd",True)})
    assert c.calls==[]
def test_amount_mismatch():
    with pytest.raises(ValueError): checked_prices(Catalog(),["a"],{"a":PriceExpectation("usd",101,"month")})
def test_interval_mismatch():
    with pytest.raises(ValueError): checked_prices(Catalog(),["a"],{"a":PriceExpectation("usd",100,"year")})
