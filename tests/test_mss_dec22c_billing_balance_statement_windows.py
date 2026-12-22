from pyweb import billing_customer_balance as m
import pytest
rows=[{'id':'cbtxn_a','currency':'usd','amount':-10,'ending_balance':-10,'created':1,'type':'adjustment'},{'id':'cbtxn_b','currency':'usd','amount':4,'ending_balance':-6,'created':2,'type':'adjustment'}]

def test_balance_chain_window():
    assert m.balance_chain_window(rows,currency='usd',start=1,end=2)==(rows[0],)

def test_balance_chain_window_report():
    assert m.balance_chain_window_report(rows,currency='usd',start=1,end=3)['closing']==-6

def test_balance_chain_append():
    assert m.balance_chain_append(rows[:1],rows[1:],currency='usd')==tuple(rows)

def test_balance_chain_checkpoint():
    assert m.balance_chain_checkpoint(rows,currency='usd')['closing']==-6

def test_balance_chain_verify():
    assert m.balance_chain_verify(rows,m.balance_chain_checkpoint(rows,currency='usd'),currency='usd')==tuple(rows)

def test_balance_chain_reconcile_extension():
    assert m.balance_chain_reconcile_extension(rows[:1],rows,currency='usd')==(rows[1],)

def test_balance_chain_require_opening():
    assert m.balance_chain_require_opening(rows,0,currency='usd')==tuple(rows)

def test_balance_chain_require_closing():
    assert m.balance_chain_require_closing(rows,-6,currency='usd')==tuple(rows)

def test_balance_chain_reconcile_statement():
    assert m.balance_chain_reconcile_statement(rows,currency='usd',opening=0,closing=-6)['credits']==10

def test_balance_chain_delta_report():
    assert m.balance_chain_delta_report(rows[:1],rows,currency='usd')['delta']==4

