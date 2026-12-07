import pytest
from pyweb.billing_ledger_validation import reconcile

def row(id,amount,currency="USD"):
    return {"reference":id,"amount_minor":amount,"currency":currency}

def test_reconcile():
    result=reconcile([row("a",10),row("b",20)],[row("a",10),row("b",18)])
    assert result["matched"]==["a"]
    assert result["difference_minor"]=={"USD":2}
    assert result["exceptions"][0]["reference"]=="b"

def test_missing():
    assert reconcile([row("a",1,"EUR")],[row("b",3)])["difference_minor"]=={"EUR":1,"USD":-3}

def test_duplicate():
    with pytest.raises(ValueError): reconcile([row("a",1),row("a",1)],[])
