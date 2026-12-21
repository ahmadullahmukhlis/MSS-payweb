import pytest
from pydantic import BaseModel
from pyweb import queue_handler_typed_validation as q
class Job(BaseModel):
    n:int
    label:str="x"
S={"run":Job}
def test_optional(): assert q.schema_optional_fields(Job)==("label",)
def test_unknown(): assert q.schema_unknown_fields(Job,{"n":1,"x":2})==("x",)
def test_exact():
    with pytest.raises(ValueError): q.parse_job_exact(Job,{"n":1,"x":2})
def test_registry(): assert q.schema_registry(S)==S
def test_report(): assert q.schema_registry_report(S)["run"]["required"]==("n",)
def test_document(): assert q.typed_job_document("run",{"n":1},S)["payload"]=={"n":1,"label":"x"}
def test_batch(): assert len(q.typed_job_batch([{"name":"run","payload":{"n":1}}],S))==1
def test_dispatch():
    class Queue:
        def dispatch(self,name,payload,**options): return (name,payload["n"],options["session"])
    assert q.dispatch_typed_batch(Queue(),[{"name":"run","payload":{"n":1}}],S,session="s")== (("run",1,"s"),)
def test_exact_handler(): assert q.exact_handler(Job,lambda j:j.n)({"n":3})==3
def test_register():
    class Queue:
        def __init__(self): self.callbacks={}
        def register(self,name,callback): self.callbacks[name]=callback
    queue=Queue();q.register_exact_handlers(queue,S,{"run":lambda j:j.n})
    assert queue.callbacks["run"]({"n":2})==2
