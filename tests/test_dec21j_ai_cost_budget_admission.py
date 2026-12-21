from decimal import Decimal
from pyweb.ai_completion_cost_estimate import TokenPrice

from pyweb.ai_completion_cost_estimate import price_catalog, price_documents, price_from_documents, price_changes, estimate_token_budget, estimate_max_output_tokens, cost_budget_report, cost_budget_require, cost_estimate_compare, cost_quote

def test_price_catalog():
    p={'m':TokenPrice('1','2')}
    assert price_catalog(p)==p


def test_price_documents():
    p={'m':TokenPrice('1','2')}
    assert price_documents(p)['m']['input_per_million']=='1'


def test_price_from_documents():
    p={'m':TokenPrice('1','2')}
    assert price_from_documents(price_documents(p))==p


def test_price_changes():
    p={'m':TokenPrice('1','2')}
    assert price_changes({},p)['added']==('m',)


def test_estimate_token_budget():
    p={'m':TokenPrice('1','2')}
    assert estimate_token_budget('m',1000000,0,p)==Decimal(1)


def test_estimate_max_output_tokens():
    p={'m':TokenPrice('1','2')}
    assert estimate_max_output_tokens('m',0,p,budget='1',maximum=1000000)==500000


def test_cost_budget_report():
    p={'m':TokenPrice('1','2')}
    assert cost_budget_report([],p,budget='1')['remaining']==Decimal(1)


def test_cost_budget_require():
    p={'m':TokenPrice('1','2')}
    assert cost_budget_require([],p,budget='0')['within_budget']


def test_cost_estimate_compare():
    p={'m':TokenPrice('1','2')}
    assert cost_estimate_compare('m',1,1,p)=={'m':Decimal(0)}


def test_cost_quote():
    p={'m':TokenPrice('1','2')}
    assert cost_quote('m',1,1,p,budget='0')['admitted'] is False
