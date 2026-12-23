from pyweb.events_listener_contract_audit import *
class Bus:
    def __init__(self): self.calls=[]
    def listen(self,name,cb): self.calls.append((name,cb))
def registry(): return EventContracts(Bus(),{"created":["a","b"],"updated":["c"]})
def callback(*args): pass
def registered():
    r=registry();r.listen_contracts({("created","a"):callback,("updated","c"):callback});return r

def test_required_pairs():
    assert registry().required_pairs()==(("created","a"),("created","b"),("updated","c"))

def test_registered_pairs():
    assert registry().registered_pairs()==()

def test_ready_events():
    assert registry().ready_events()==()

def test_pending_events():
    assert registry().pending_events()==("created","updated")

def test_listener_callback():
    assert registered().listener_callback("created","a") is callback

def test_listener_coverage():
    assert registry().listener_coverage("created")=={"required":2,"registered":0,"missing":2}

def test_require_events():
    assert registered().require_events(["updated"])==("updated",)

def test_contract_changes():
    assert registry().contract_changes(EventContracts(Bus(),{"created":["a"]}))["removed"]==(("created","b"),("updated","c"))

def test_listen_contracts():
    assert registry().listen_contracts({("created","a"):callback,("updated","c"):callback})==2

def test_deployment_report():
    assert registered().deployment_report()["ready"] is False
