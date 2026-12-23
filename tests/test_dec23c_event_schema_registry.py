from pyweb.events_handler_type_validation import *
class Payload(BaseModel):
    n:int
class Bus:
    def __init__(self): self.listeners={}
    def listen(self,name,callback): self.listeners[name]=callback
    def dispatch(self,name,payload): return self.listeners[name](payload)
def registry(): return {"created":Payload}
def dispatch_test():
    b=Bus();event_listen_registry(b,registry(),{"created":lambda p:p.n});return event_dispatch_validated(b,registry(),"created",{"n":1})==1
def batch_test():
    b=Bus();event_listen_registry(b,registry(),{"created":lambda p:p.n});return event_dispatch_batch(b,registry(),[{"name":"created","payload":{"n":2}}])==(2,)

def test_event_schema_registry():
    assert event_schema_registry(registry())==registry()

def test_event_schema_for():
    assert event_schema_for(registry(),"created") is Payload

def test_event_schema_merge():
    assert set(event_schema_merge(registry(),{"deleted":Payload}))=={"created","deleted"}

def test_event_schema_json():
    assert "n" in event_schema_json(registry())["created"]["properties"]

def test_event_validate_named():
    assert event_validate_named(registry(),"created",{"n":1}).n==1

def test_event_dump_named():
    assert event_dump_named(registry(),"created",{"n":1})=={"n":1}

def test_event_listen_registry():
    assert event_listen_registry(Bus(),registry(),{"created":lambda p:p.n})["created"]({"n":1})==1

def test_event_dispatch_validated():
    assert dispatch_test()

def test_event_validate_envelopes():
    assert event_validate_envelopes(registry(),[{"name":"created","payload":{"n":1}}])==({"name":"created","payload":{"n":1}},)

def test_event_dispatch_batch():
    assert batch_test()
