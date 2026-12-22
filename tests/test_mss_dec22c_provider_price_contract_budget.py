from pyweb import billing_provider_price_expectations as m
import pytest
a={'basic':m.PriceExpectation('usd',100,'month')}
b={'basic':m.PriceExpectation('usd',120,'month')}

def test_expectation_require_digest():
    assert m.expectation_require_digest(a,m.expectation_digest(a))==a

def test_expectation_select():
    assert m.expectation_select(a,['basic'])==a

def test_expectation_merge():
    assert m.expectation_merge(a,a)==a

def test_expectation_require_currency():
    assert m.expectation_require_currency(a,'usd')==a

def test_expectation_require_interval():
    assert m.expectation_require_interval(a,'month')==a

def test_expectation_require_compatible():
    assert m.expectation_require_compatible(a,b)=={'basic':20}

def test_expectation_require_delta_budget():
    assert m.expectation_require_delta_budget(a,b,20)=={'basic':20}

def test_expectation_quote_total():
    assert m.expectation_quote_total(a,{'basic':3})['amount_minor']==300

def test_expectation_require_quote_budget():
    assert m.expectation_require_quote_budget(a,{'basic':2},200)['amount_minor']==200

def test_checked_catalog_quote():
    assert callable(m.checked_catalog_quote)
