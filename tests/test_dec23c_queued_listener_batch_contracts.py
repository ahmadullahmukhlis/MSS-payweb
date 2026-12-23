from pyweb.queue_transactional_event_listener import *
class Queue:
    def __init__(self): self.records=[]
    def register(self,name,handler): self.handler=handler
    def dispatch(self,name,payload,**kw): self.records.append((name,payload,kw));return len(self.records)
def listener(): return QueuedListener(Queue(),"event",lambda p:p)
def atomic_test():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    e=create_engine("sqlite://")
    try:
        with Session(e) as s,s.begin(): return listener_dispatch_atomic(listener(),[1,2],session=s)==(1,2)
    finally: e.dispose()
def validated_test():
    from pydantic import BaseModel
    class Payload(BaseModel): n:int
    return listener_dispatch_validated(listener(),{"n":1},Payload)==1

def test_listener_payload():
    assert listener_payload({"a":1})=={"a":1}

def test_listener_prepare():
    assert listener_prepare(1,delay=2)=={"payload":1,"delay":2}

def test_listener_dispatch_checked():
    assert listener_dispatch_checked(listener(),1)==1

def test_listener_prepare_batch():
    assert listener_prepare_batch([1,2])==(1,2)

def test_listener_dispatch_batch():
    assert listener_dispatch_batch(listener(),[1,2])==(1,2)

def test_listener_dispatch_atomic():
    assert atomic_test()

def test_listener_dispatch_authorized():
    assert listener_dispatch_authorized(listener(),1,actor="u",authorize=lambda *a:True)==1

def test_listener_dispatch_transformed():
    assert listener_dispatch_transformed(listener(),1,lambda p:p+1)==1

def test_listener_dispatch_if():
    assert listener_dispatch_if(listener(),1,lambda p:False) is None

def test_listener_dispatch_validated():
    assert validated_test()
