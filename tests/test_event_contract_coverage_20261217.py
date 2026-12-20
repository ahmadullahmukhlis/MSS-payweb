import pytest
from pyweb import events_listener_contract_audit as m
class Bus:
    def listen(self,name,callback):pass
def contracts():return m.EventContracts(Bus(),{"order":["audit","mail"],"user":["audit"]})
def callback(*args):pass

def test_event_names():
    assert contracts().event_names()==("order","user")

def test_required_for():
    assert contracts().required_for("order")==("audit","mail")

def test_registered_for():
    c=contracts();c.listen("order","audit",callback);assert c.registered_for("order")==("audit",)

def test_missing_for():
    assert contracts().missing_for("user")==("audit",)

def test_is_registered():
    assert not contracts().is_registered("order","audit")

def test_event_ready():
    assert not contracts().event_ready("order")

def test_require_event():
    with pytest.raises(RuntimeError):
        contracts().require_event("order")

def test_coverage():
    assert contracts().coverage()=={"required":3,"registered":0,"missing":3}

def test_report():
    assert contracts().report()["user"]["missing"]==("audit",)

def test_listen_many():
    c=contracts();assert c.listen_many("order",{"audit":callback,"mail":callback})==2 and c.event_ready("order")
