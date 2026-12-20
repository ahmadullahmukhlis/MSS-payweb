import pytest
from pyweb import queue_payload_contracts as m
from pydantic import BaseModel
from datetime import datetime, timezone

class Payload(BaseModel):
    value: int
    label: str = "default"

class FakeQueue:
    def register(self,*args,**kwargs): pass
    def dispatch_at(self,*args,**kwargs): return args,kwargs
    def batch(self,*args,**kwargs): return args,kwargs
    def chain(self,*args,**kwargs): return args,kwargs

def contract():
    return m.JobContract(FakeQueue(),"task",Payload,lambda value: value)

def test_task_1():
    """Validate input as declared job model."""
    assert contract().validate_payload({"value":3}).value==3

def test_task_2():
    """Serialize validated job including defaults."""
    assert contract().serialize_payload({"value":3})=={"value":3,"label":"default"}

def test_task_3():
    """Expose Pydantic JSON schema."""
    assert contract().payload_schema()["type"]=="object"

def test_task_4():
    """Inspect required payload fields."""
    assert contract().required_payload_fields()==("value",)

def test_task_5():
    """Prepare a typed job tuple."""
    assert contract().prepare_job({"value":1})==("task",{"value":1,"label":"default"})

def test_task_6():
    """Bound preparation of job groups."""
    with pytest.raises(ValueError):
        contract().prepare_jobs([{"value":1},{"value":2}],maximum=1)

def test_task_7():
    """Dispatch validated job at a scheduled instant."""
    when=datetime(2027,1,1,tzinfo=timezone.utc)
    args,kwargs=contract().dispatch_at({"value":1},when,session="transaction")
    assert args==("task",when,{"value":1,"label":"default"}) and kwargs=={"session":"transaction"}

def test_task_8():
    """Dispatch typed batch."""
    args,kwargs=contract().dispatch_batch([{"value":1}],session="transaction")
    assert args[0][0][0]=="task" and kwargs["session"]=="transaction"

def test_task_9():
    """Dispatch ordered typed chain."""
    args,_=contract().dispatch_chain([{"value":2},{"value":1}])
    assert [p["value"] for _,p in args[0]]==[2,1]

def test_task_10():
    """Apply serialized payload size budget."""
    with pytest.raises(ValueError):
        contract().validate_bounded({"value":1},max_bytes=1)
