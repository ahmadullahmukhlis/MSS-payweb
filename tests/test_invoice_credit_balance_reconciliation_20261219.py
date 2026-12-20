import pytest
from pyweb import billing_customer_balance as m
def row(identity="cbtxn_a",amount=-10,end=-10,created=1):
    return {"id":identity,"amount":amount,"ending_balance":end,"currency":"usd","created":created,"type":"adjustment"}

def test_validate_currency():
    with pytest.raises(ValueError):m.validate_currency("USD")

def test_validate_amount():
    with pytest.raises(ValueError):m.validate_amount(True)

def test_balance_record():
    assert m.balance_record(row())["amount"]==-10

def test_opening_balance():
    assert m.opening_balance(row())==0

def test_validate_chain():
    with pytest.raises(ValueError):m.validate_chain([row(),row("cbtxn_b",amount=1,end=3,created=2)],currency="usd")

def test_chain_totals():
    assert m.chain_totals([row()],currency="usd")["credits"]==10

def test_balance_matches():
    assert m.balance_matches({"currency":"usd","amount":-10},[row()],currency="usd")

def test_require_balance_match():
    with pytest.raises(ValueError):m.require_balance_match({"currency":"usd","amount":0},[row()],currency="usd")

def test_type_totals():
    assert m.type_totals([row()],currency="usd")=={"adjustment":-10}

def test_reconciliation_report():
    assert m.reconciliation_report({"currency":"usd","amount":-10},[row()],currency="usd")["matches"]
