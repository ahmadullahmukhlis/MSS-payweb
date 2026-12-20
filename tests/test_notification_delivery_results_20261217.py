import pytest
from pyweb import notification_delivery_fanout as m

def test_delivery_names():
    assert m.delivery_names([m.Delivery("mail",True)])==("mail",)

def test_accepted_channels():
    assert m.accepted_channels([m.Delivery("mail",True),m.Delivery("sms",False)])==("mail",)

def test_failed_channels():
    assert m.failed_channels([m.Delivery("mail",False)])==("mail",)

def test_delivery_counts():
    assert m.delivery_counts([m.Delivery("mail",False)])=={"total":1,"accepted":0,"failed":1}

def test_failure_types():
    assert m.failure_types([m.Delivery("mail",False,"OSError")])=={"mail":"OSError"}

def test_all_accepted():
    assert not m.all_accepted([])

def test_require_delivery():
    with pytest.raises(RuntimeError):
        m.require_delivery([],"mail")

def test_retry_failed():
    assert m.retry_failed({"mail":lambda r,v:None},"u","x",[m.Delivery("mail",False)],selected=["mail"])[0].accepted

def test_merge_attempts():
    assert m.merge_attempts([m.Delivery("mail",False)],[m.Delivery("mail",True)])==(m.Delivery("mail",True),)

def test_delivery_report():
    assert m.delivery_report([m.Delivery("mail",False,"OSError")])["errors"]=={"mail":"OSError"}
