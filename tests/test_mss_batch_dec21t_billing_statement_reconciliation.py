from pyweb import billing_balance_statement_contract as m
import pytest
rows=[{'id':'a','sequence':1,'amount_minor':10,'ending_minor':110,'currency':'AFN'},{'id':'b','sequence':2,'amount_minor':-5,'ending_minor':105,'currency':'AFN'}]
report=m.balance_statement(100,rows,currency='AFN')

def test_statement_net():
    assert m.statement_net(report)==5

def test_statement_reconcile():
    assert m.statement_reconcile(report)==report

def test_statement_require_closing():
    assert m.statement_require_closing(report,105)==report

def test_statement_turnover():
    assert m.statement_turnover(report)==15

def test_statement_change_report():
    assert m.statement_change_report(report)=={'net_minor':5,'turnover_minor':15,'movement_count':2}

def test_statement_join():
    assert m.statement_join(report,m.balance_statement(105,[],currency='AFN'))==report

def test_statement_digest():
    assert len(m.statement_digest(report))==64

def test_statement_require_currency():
    assert m.statement_require_currency(report,'AFN')==report

def test_statement_compare():
    assert m.statement_compare(report,report)['closing_minor']==0

def test_statement_require_turnover():
    assert m.statement_require_turnover(report,15)==report
