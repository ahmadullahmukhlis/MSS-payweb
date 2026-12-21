from pyweb import billing_ledger_validation as m
import pytest
a=[{'reference':'a','currency':'AFN','amount_minor':10},{'reference':'b','currency':'AFN','amount_minor':20}]
b=[{'reference':'a','currency':'AFN','amount_minor':12},{'reference':'c','currency':'USD','amount_minor':5}]
r=m.reconcile(a,b)

def test_exception_index():
    assert set(m.exception_index(r))=={'a','b','c'}

def test_exception_count():
    assert m.exception_count(r)==3

def test_reference_count():
    assert m.reference_count(r)==3

def test_match_ratio():
    assert m.match_ratio(r)==0

def test_exception_categories():
    assert m.exception_categories(r)['missing']==('b',)

def test_exception_absolute_differences():
    assert m.exception_absolute_differences(r)=={'AFN':22,'USD':5}

def test_exception_require_budget():
    assert m.exception_require_budget(r,{'AFN':22,'USD':5})=={'AFN':22,'USD':5}

def test_exception_currency_report():
    assert m.exception_currency_report(r,'USD')==('c',)

def test_reconciliation_require_match_ratio():
    assert m.reconciliation_require_match_ratio(m.reconcile(a,a),1)==1

def test_reconciliation_audit():
    assert m.reconciliation_audit(a,b)['absolute_differences']['AFN']==22
