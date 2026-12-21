from pyweb import billing_fx_quote_lifetime as m
import pytest
q=m.FXQuote('USD','AFN','70',100,200)

def test_quote_lifetime():
    assert m.quote_lifetime(q)==100

def test_quote_state():
    assert m.quote_state(q,200)=='expired'

def test_quote_age():
    assert m.quote_age(q,120)==20

def test_quote_remaining():
    assert m.quote_remaining(q,120)==80

def test_quote_pair():
    assert m.quote_pair(q)==('USD','AFN')

def test_quote_require_active():
    assert m.quote_require_active(q,120)==q

def test_quote_document():
    assert m.quote_document(q)['rate']=='70'

def test_quote_from_document():
    assert m.quote_from_document(m.quote_document(q))==q

def test_quote_conversion_report():
    assert m.quote_conversion_report(q,100,now=120)['target_minor']==7000

def test_quote_batch_report():
    assert m.quote_batch_report(q,[100,200],now=120)['net_minor']==21000
