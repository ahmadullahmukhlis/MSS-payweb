import pytest
from pyweb.billing_refund_reconciliation import refund_balance

def test_balance():
    result=refund_balance(100,[{"id":"a","amount_minor":30,"state":"succeeded"},{"id":"b","amount_minor":20,"state":"pending"}])
    assert result["available_minor"]==50
    assert not result["overallocated"]
    assert refund_balance(10,[{"id":"a","amount_minor":11,"state":"pending"}])["overallocated"]

def test_invalid():
    with pytest.raises(ValueError):refund_balance(10,[{"id":"x","amount_minor":0,"state":"pending"}])
