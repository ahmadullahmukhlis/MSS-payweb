import pytest
from pydantic import BaseModel,ValidationError
from pyweb.queue_payload_contracts import JobContract

def test_contract():
    class Payload(BaseModel):
        count:int
    class Queue:
        def register(self,name,handler,**kw): self.handler=handler
        def dispatch(self,name,payload,**kw): return self.handler(payload)
    job=JobContract(Queue(),"example",Payload,lambda p:p.count+1)
    assert job.dispatch({"count":2})==3
    with pytest.raises(ValidationError): job.dispatch({})
