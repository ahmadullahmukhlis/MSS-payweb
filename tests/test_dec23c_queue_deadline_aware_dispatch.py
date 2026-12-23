from pyweb.queue_deadline_handlers import *
import asyncio
class Queue:
    def __init__(self): self.rows=[]
    def dispatch(self,name,payload,**kw): self.rows.append((name,payload,kw));return len(self.rows)
async def async_identity(value): return value
def atomic_test():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    e=create_engine("sqlite://")
    try:
        with Session(e) as s,s.begin(): return deadline_dispatch_atomic(Queue(),[("a",1,Deadline(10),0)],session=s,clock=lambda:5)==(1,)
    finally: e.dispose()

def test_deadline_minimum():
    assert deadline_minimum(Deadline(10),Deadline(5))==Deadline(5)

def test_deadline_child():
    assert deadline_child(Deadline(10),8,clock=lambda:5)==Deadline(10)

def test_deadline_delay_allowed():
    assert deadline_delay_allowed(Deadline(10),4,clock=lambda:5)

def test_deadline_require_runtime():
    assert deadline_require_runtime(Deadline(10),5,clock=lambda:5)==Deadline(10)

def test_deadline_prepare_batch():
    assert deadline_prepare_batch([("a",1,Deadline(10),0)],clock=lambda:5)[0][0]=="a"

def test_deadline_dispatch_batch():
    assert deadline_dispatch_batch(Queue(),[("a",1,Deadline(10),0)],clock=lambda:5)==(1,)

def test_deadline_dispatch_atomic():
    assert atomic_test()

def test_deadline_partition():
    assert len(deadline_partition([deadline_payload(1,Deadline(1))],clock=lambda:2)["expired"])==1

def test_async_deadline_handler():
    assert asyncio.run(async_deadline_handler(lambda x:x+1,clock=lambda:1)(deadline_payload(2,Deadline(5))))==3

def test_async_deadline_timeout():
    assert asyncio.run(async_deadline_timeout(async_identity,clock=lambda:1)(deadline_payload(2,Deadline(5))))==2
