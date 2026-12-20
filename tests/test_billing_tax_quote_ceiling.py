import pytest
from pyweb.billing_tax_quote_adapter import TaxLine
from pyweb.billing_tax_quote_ceiling import capped_tax_quote
def run(tax=10,net=100,**kw):
    opts=dict(jurisdiction='test',maximum_tax_bps=1000)
    opts.update(kw)
    return capped_tax_quote(lambda *a:{'a':tax},'usd',[TaxLine('a',net,'standard')],**opts)

def test_within_ceiling():
    assert run()['total_minor']==110

def test_currency():
    assert run()['currency']=='USD'

def test_zero_tax():
    assert run(tax=0,maximum_tax_bps=0)['tax_minor']==0

def test_above_rate():
    with pytest.raises(ValueError): run(tax=11)

def test_zero_net():
    with pytest.raises(ValueError): run(tax=1,net=0)

def test_total_ceiling():
    with pytest.raises(ValueError): run(maximum_total_minor=109)

def test_net_ceiling():
    with pytest.raises(ValueError): run(maximum_total_minor=99)

def test_negative_provider_tax():
    with pytest.raises(ValueError): run(tax=-1)

def test_invalid_rate():
    with pytest.raises(ValueError): run(maximum_tax_bps=True)

def test_missing_provider_line():
    with pytest.raises(ValueError): capped_tax_quote(lambda *a:{},'USD',[TaxLine('a',100,'x')],jurisdiction='x',maximum_tax_bps=1000)
