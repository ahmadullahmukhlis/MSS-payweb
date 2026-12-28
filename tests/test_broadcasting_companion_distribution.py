import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/broadcasting/src"))
    return importlib.import_module("mss_pyweb_broadcasting")
@pytest.fixture
def setup(pkg):
    calls=[]
    class Transport:
        def publish(self,channel,payload):calls.append((channel,payload));return 1
    policy=pkg.ChannelPolicy();policy.register("orders.{id}",lambda user,id:str(user)==id)
    return pkg.Publisher(Transport(),pkg.EventSchemas({"updated":{"status":str}}),policy),calls,policy
def test_publish(setup):
    p,c,_=setup;assert p.publish(1,"orders.1","updated",{"status":"ok"})==1
    assert c==[("orders.1",{"event":"updated","data":{"status":"ok"}})]
@pytest.mark.parametrize("user,channel",[(None,"orders.1"),(2,"orders.1"),(1,"unknown"),(1,"orders.1.extra")])
def test_denied(setup,user,channel):
    p,c,_=setup
    with pytest.raises(PermissionError):p.publish(user,channel,"updated",{"status":"ok"})
    assert not c
@pytest.mark.parametrize("event,data",[("missing",{}),("updated",{"status":1}),("updated",{"status":"ok","extra":1}),("updated",{})])
def test_schema(setup,event,data):
    p,c,_=setup
    with pytest.raises(ValueError):p.publish(1,"orders.1",event,data)
    assert not c
def test_duplicate_channel_shape(setup):
    p,c,policy=setup
    with pytest.raises(ValueError,match="Duplicate channel shape"):
        policy.register("orders.{other}",lambda user,other:True)
    assert p.publish(1,"orders.1","updated",{"status":"ok"})==1
    with pytest.raises(PermissionError):
        p.publish(2,"orders.1","updated",{"status":"ok"})
    assert c==[("orders.1",{"event":"updated","data":{"status":"ok"}})]

def test_ambiguous(setup):
    p,c,policy=setup
    policy.register("orders.1",lambda user:True)
    with pytest.raises(PermissionError):
        p.publish(1,"orders.1","updated",{"status":"ok"})
    assert not c
    assert p.publish(2,"orders.2","updated",{"status":"ok"})==1
