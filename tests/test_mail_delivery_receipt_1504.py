import pytest
from datetime import datetime,timezone
from pyweb.mail_delivery_receipt import DeliveryReceipt
def test_receipt():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert DeliveryReceipt("x",("a",),(),t).complete
    assert DeliveryReceipt("x",("a",),("b",),t).partial
    assert not DeliveryReceipt("x",(),("b",),t).complete
    assert DeliveryReceipt("x",("a",),(),t).as_dict()["accepted_count"]==1
    with pytest.raises(ValueError): DeliveryReceipt("x",("a",),("a",),t)
