from datetime import datetime,timezone
from pyweb.mail_delivery_receipt import DeliveryReceipt

def test_receipt_outcomes():
    now=datetime.now(timezone.utc)
    assert DeliveryReceipt("id",("a",),(),now).outcome=="accepted"
    partial=DeliveryReceipt("id",("a",),("b",),now)
    assert partial.outcome=="partial"
    assert partial.recipient_count==2
    assert DeliveryReceipt("id",(),("b",),now).outcome=="refused"
    assert DeliveryReceipt("id",(),(),now).outcome=="empty"
