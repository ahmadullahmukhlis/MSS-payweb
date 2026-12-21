from pyweb import billing_provider_price_expectations as m
import pytest
p={'basic':m.PriceExpectation('usd',100,'month'),'pro':m.PriceExpectation('usd',200,'month')}

def test_validate_expectations():
    assert m.validate_expectations(p)==p

def test_expectation_document():
    assert m.expectation_document(p)['basic']['amount_minor']==100

def test_expectation_from_document():
    assert m.expectation_from_document(m.expectation_document(p))==p

def test_expectation_currencies():
    assert m.expectation_currencies(p)==('usd',)

def test_expectation_groups():
    assert m.expectation_groups(p)=={('usd','month'):('basic','pro')}

def test_expectation_changes():
    assert m.expectation_changes(p,{'basic':p['basic']})['removed']==('pro',)

def test_expectation_digest():
    assert len(m.expectation_digest(p))==64

def test_expectation_price_deltas():
    assert m.expectation_price_deltas(p,p)=={'basic':0,'pro':0}

def test_expectation_require_unchanged():
    assert m.expectation_require_unchanged(p,p)

def test_checked_catalog_report():
    assert _check()['checked']==('basic','pro')

def _check():
    class Catalog(m.PriceCatalog):
        def inspect(self,plan):
            v=p[plan]
            return {'plan':plan,'currency':v.currency,'amount_minor':v.amount_minor,'interval':v.interval}
    return m.checked_catalog_report(Catalog(None),p)
