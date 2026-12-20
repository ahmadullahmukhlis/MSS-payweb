import pytest
from pyweb import billing_drafts as m
def item(identity="ii_a",amount=10):
    return {"id":identity,"invoice":"in_a","currency":"usd","amount":amount,"quantity":1}

def test_validate_currency():
    with pytest.raises(ValueError):m.validate_currency("USD")

def test_validate_item():
    assert m.validate_item(item(),"in_a","usd")["amount"]==10

def test_validate_items():
    with pytest.raises(ValueError):m.validate_items([item(),item()],"in_a","usd")

def test_item_totals():
    assert m.item_totals([item(),item("ii_b",-3)],"in_a","usd")["net"]==7

def test_require_item_total():
    with pytest.raises(ValueError):m.require_item_total([item()],"in_a","usd",11)

def test_item_changes():
    assert m.item_changes([item()],[item(amount=11)],"in_a","usd")["changed"]==("ii_a",)

def test_invoice_item_report():
    assert m.invoice_item_report([item()],"in_a","usd",expected=8)["difference"]==2

def test_require_item_budget():
    with pytest.raises(ValueError):m.require_item_budget([item()],"in_a","usd",max_absolute=9)

def test_item_amounts():
    assert m.item_amounts([item()],"in_a","usd")=={"ii_a":10}

def test_reconcile_draft_items():
    assert m.reconcile_draft_items({"id":"in_a","currency":"usd","status":"draft"},[item()])["net"]==10
