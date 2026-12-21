from pyweb.queue_payload_contracts import JobContract
from pydantic import BaseModel,ValidationError
import pytest
class Payload(BaseModel):
    id:int
    label:str='default'
class Queue:
    def register(self,*args,**kwargs): pass
    def batch(self,jobs,**kwargs): return jobs
q=JobContract(Queue(),'example',Payload,lambda p:p)


def test_payload_fields():
    assert q.payload_fields()==('id','label')

def test_optional_payload_fields():
    assert q.optional_payload_fields()==('label',)

def test_payload_errors():
    assert q.payload_errors({})==({'location':('id',),'type':'missing'},)

def test_payload_valid():
    assert q.payload_valid({'id':1})

def test_payload_invalid():
    assert q.payload_invalid({})

def test_payload_size():
    assert q.payload_size({'id':1})==len(b'{"id":1,"label":"default"}')

def test_payload_digest():
    assert q.payload_digest({'id':1})==q.payload_digest({'id':1,'label':'default'})

def test_prepare_bounded_job():
    assert q.prepare_bounded_job({'id':1})==('example',{'id':1,'label':'default'})

def test_prepare_bounded_jobs():
    assert len(q.prepare_bounded_jobs([{'id':1},{'id':2}]))==2

def test_dispatch_bounded_batch():
    assert _dispatch()==[('example',{'id':1,'label':'default'})]

def _dispatch():
    return q.dispatch_bounded_batch([{'id':1}])

def test_payload_budget():
    with pytest.raises(ValueError): q.prepare_bounded_jobs([{'id':1}],max_bytes=1)
