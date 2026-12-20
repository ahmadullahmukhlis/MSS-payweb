import pytest
from pyweb.billing_balance_statement_contract import balance_statement
def row(amount=10,end=10,id='a',seq=1,currency='USD'): return dict(id=id,sequence=seq,amount_minor=amount,ending_minor=end,currency=currency)
def run(rows,opening=0,**kw): return balance_statement(opening,rows,currency='USD',**kw)

def test_opening_only():
    assert run([],opening=20)['closing_minor']==20

def test_debit():
    assert run([row()])['debits_minor']==10

def test_credit():
    assert run([row(-10,-10)])['credits_minor']==10

def test_continuity():
    assert run([row(),row(-4,6,id='b',seq=2)])['closing_minor']==6

def test_opening_applied():
    assert run([row(10,30)],opening=20)['closing_minor']==30

def test_invalid_ending():
    with pytest.raises(ValueError): run([row(end=11)])

def test_wrong_currency():
    with pytest.raises(ValueError): run([row(currency='AFN')])

def test_duplicate_id():
    with pytest.raises(ValueError): run([row(),row(end=20,seq=2)])

def test_sequence_order():
    with pytest.raises(ValueError): run([row(),row(end=20,id='b',seq=1)])

def test_inventory_bound():
    with pytest.raises(ValueError): run([row(),row(end=20,id='b',seq=2)],maximum=1)
