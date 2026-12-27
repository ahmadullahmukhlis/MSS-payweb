import pytest
from pyweb.cashier_refund_detail import refund_checked_inventory, refund_summary_checked
from pyweb.billing_advanced import BillingError

def test_text_inventory():
    with pytest.raises(ValueError):refund_checked_inventory("bad")

def test_timestamp():
    with pytest.raises(BillingError):refund_summary_checked({"id":"re_a","payment_intent":"pi_a","amount":1,"currency":"usd","status":"succeeded","created":2**63})
