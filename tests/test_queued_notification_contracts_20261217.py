import pytest
from pyweb import notification_queue_adapter as m
class Queue:
    def register(self,n,c):self.callback=c
    def dispatch(self,n,p,**kw):return p
def jobs():return m.NotificationJobs(Queue(),{"email":lambda i,r,v:(i,r,v)})

def test_channel_names():
    assert jobs().channel_names()==("email",)

def test_has_channel():
    assert not jobs().has_channel("sms")

def test_prepare():
    assert jobs().prepare("email","a","u","hi")["delivery_id"]=="a"

def test_payload_size():
    assert jobs().payload_size({"a":1})==7

def test_dispatch_checked():
    assert jobs().dispatch_checked("email","a","u","hi")["message"]=="hi"

def test_prepare_batch():
    j=jobs();p=j.prepare("email","a","u","hi")
    with pytest.raises(ValueError):j.prepare_batch([p,p])

def test_dispatch_batch():
    j=jobs();assert len(j.dispatch_batch([j.prepare("email","a","u","hi")]))==1

def test_batch_report():
    j=jobs();assert j.batch_report([j.prepare("email","a","u","hi")])["channels"]=={"email":1}

def test_deliver_checked():
    j=jobs();assert j.deliver_checked(j.prepare("email","a","u","hi"))==("a","u","hi")

def test_require_channels():
    with pytest.raises(ValueError):jobs().require_channels(["sms"])
