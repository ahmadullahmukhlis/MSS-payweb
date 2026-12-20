import pytest
from pyweb.billing_provider_price_catalog import PriceCatalog
from pyweb.billing_provider_price_expectations import checked_price,PriceExpectation
class Catalog(PriceCatalog):
    def __init__(self,**kw): self.calls=[];self.row=dict(plan='basic',currency='usd',amount_minor=100,interval='month');self.row.update(kw)
    def inspect(self,plan): self.calls.append(plan);return self.row
def run(c=None,rule=None,plan='basic'):
    return checked_price(Catalog() if c is None else c,plan,{'basic':PriceExpectation('usd',100,'month') if rule is None else rule})

def test_matching():
    assert run()['amount_minor']==100

def test_currency_mismatch():
    with pytest.raises(ValueError): run(Catalog(currency='afn'))

def test_amount_mismatch():
    with pytest.raises(ValueError): run(Catalog(amount_minor=101))

def test_interval_mismatch():
    with pytest.raises(ValueError): run(Catalog(interval='year'))

def test_plan_mismatch():
    with pytest.raises(ValueError): run(Catalog(plan='other'))

def test_one_time():
    assert run(Catalog(interval=None),PriceExpectation('usd',100))['interval'] is None

def test_unknown_plan_no_call():
    c=Catalog()
    with pytest.raises(ValueError): run(c,plan='missing')
    assert c.calls==[]

def test_invalid_amount():
    with pytest.raises(ValueError): run(rule=PriceExpectation('usd',-1,'month'))

def test_invalid_interval():
    with pytest.raises(ValueError): run(rule=PriceExpectation('usd',100,'hour'))

def test_boolean_amount():
    with pytest.raises(ValueError): run(rule=PriceExpectation('usd',True,'month'))
