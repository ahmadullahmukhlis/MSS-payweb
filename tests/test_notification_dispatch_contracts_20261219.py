import pytest
from pyweb import notification_queue_adapter as m
class Queue:
    def register(self,n,c):self.callback=c
    def dispatch(self,n,p,**kw):return p
def adapter():return m.NotificationJobs(Queue(),{"email":lambda i,r,v:(i,r,v)})
def entry():return {"channel":"email","delivery_id":"d1","recipient":"u@example.com","message":"Hello"}

def test_validate_delivery():
    assert m.validate_delivery(adapter(),**entry())==entry()

def test_validate_entry():
    with pytest.raises(ValueError):m.validate_entry(adapter(),{})

def test_delivery_bytes():
    assert m.delivery_bytes(adapter(),entry())>5

def test_prepare_deliveries():
    with pytest.raises(ValueError):m.prepare_deliveries(adapter(),[entry(),entry()])

def test_delivery_summary():
    assert m.delivery_summary(adapter(),[entry()])["channels"]=={"email":1}

def test_dispatch_checked():
    assert m.dispatch_checked(adapter(),entry())==entry()

def test_dispatch_authorized():
    with pytest.raises(PermissionError):m.dispatch_authorized(adapter(),entry(),actor=1,authorize=lambda *a:False)

def test_dispatch_batch():
    from types import SimpleNamespace
    assert m.dispatch_batch(adapter(),[entry()],session=SimpleNamespace(in_transaction=lambda:True),actor=1,authorize=lambda *a:True)==(entry(),)

def test_deliver_checked():
    assert m.deliver_checked(adapter(),entry())==("d1","u@example.com","Hello")

def test_channel_inventory():
    assert m.channel_inventory(adapter())==("email",)
