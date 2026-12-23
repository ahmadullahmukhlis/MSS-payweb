from pyweb.queue_dispatch_admission import *
class Queue:
    def __init__(self): self.calls=[]
    def dispatch(self,name,payload,**kw): self.calls.append((name,payload,kw)); return len(self.calls)
def gate(): return AdmissionQueue(Queue(),lambda actor,name,payload: actor=="admin",authorize_snapshot=True)
def atomic_test():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    engine=create_engine("sqlite://")
    try:
        with Session(engine) as session, session.begin(): return gate().dispatch_atomic_batch("admin",[{"name":"a"}],session=session)==(1,)
    finally: engine.dispose()

def test_with_delay_budget():
    assert gate().with_delay_budget(10).max_delay==10

def test_with_authorizer():
    assert gate().with_authorizer(lambda *a:False).authorize(None,None,None) is False

def test_restrict_names():
    assert gate().restrict_names(["send"]).authorize("admin","other",None) is False

def test_require_snapshot():
    assert gate().require_snapshot().authorize_snapshot

def test_with_payload_validator():
    assert gate().with_payload_validator(lambda n,p: p==1).authorize("admin","send",1)

def test_prepare_bounded_batch():
    assert len(gate().prepare_bounded_batch("admin",[{"name":"a","payload":1}],maximum_bytes=1))==1

def test_dispatch_bounded_batch():
    assert gate().dispatch_bounded_batch("admin",[{"name":"a","payload":1}],maximum_bytes=1)==(1,)

def test_dispatch_atomic_batch():
    assert atomic_test()

def test_prepare_named_payloads():
    assert len(gate().prepare_named_payloads("admin","a",[1,2]))==2

def test_dispatch_named_payloads():
    assert gate().dispatch_named_payloads("admin","a",[1,2])==(1,2)
