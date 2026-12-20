import pytest
from pyweb.billing_tax_quote_adapter import TaxLine,quote_tax
def run(lines=None,p=lambda *a:{'a':10},**kw):
    opts=dict(jurisdiction='test');opts.update(kw)
    return quote_tax(p,'usd',[TaxLine('a',100,'standard')] if lines is None else lines,**opts)

def test_normalized_currency():
    assert run()['currency']=='USD'

def test_total():
    assert run()['total_minor']==110

def test_zero_tax():
    assert run(p=lambda *a:{'a':0})['tax_minor']==0

def test_duplicate():
    with pytest.raises(ValueError): run([TaxLine('a',1,'x')]*2)

def test_invalid_identity():
    with pytest.raises(ValueError): run([TaxLine([],1,'x')])

def test_blank_tax_code():
    with pytest.raises(ValueError): run([TaxLine('a',1,' ')])

def test_net_budget_no_call():
    with pytest.raises(ValueError): run(p=lambda *a:pytest.fail('provider'),maximum_total_minor=99)

def test_total_budget():
    with pytest.raises(ValueError): run(maximum_total_minor=109)

def test_provider_boolean():
    with pytest.raises(ValueError): run(p=lambda *a:{'a':True})

def test_inventory():
    with pytest.raises(ValueError): run([TaxLine(str(i),1,'x') for i in range(501)])
