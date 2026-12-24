from contextlib import contextmanager
import pytest
from pyweb.events_transaction_batch_dispatch import enqueue_atomic

class Session:
    def __init__(self):
        self.jobs=[]
        self.active=True
    def in_transaction(self):
        return self.active
    @contextmanager
    def begin_nested(self):
        start=len(self.jobs)
        try:
            yield
        except BaseException:
            del self.jobs[start:]
            raise

class Queue:
    handlers={"handle":lambda v:v}
    def dispatch(self,handler,payload,*,session):
        if payload["data"]=="fail":
            raise RuntimeError("insert failed")
        session.jobs.append((handler,payload))
        return len(session.jobs)

def run(session,events,**options):
    return enqueue_atomic(Queue(),events,{"created":"handle"},session=session,
        actor="operator",authorize=options.pop("authorize",lambda *a:True),**options)

def test_atomic_batch_order_and_snapshot():
    session=Session()
    value={"id":1}
    result=run(session,[("created",value),("created",2)])
    value["id"]=9
    assert session.jobs[0][1]["data"]=={"id":1}
    assert result["count"]==2
    assert result["results"]==(1,2)

def test_failed_insert_rolls_back_batch_only():
    session=Session()
    session.jobs.append("earlier")
    with pytest.raises(RuntimeError):
        run(session,[("created",1),("created","fail")])
    assert session.jobs==["earlier"]

def test_denial_before_writes():
    session=Session()
    with pytest.raises(PermissionError):
        run(session,[("created",1)],authorize=lambda *a:False)
    assert not session.jobs

@pytest.mark.parametrize("events,options",[
    ([("created",{1:"invalid"})],{}),
    ([("unknown",1)],{}),
    ([("created","long")],{"max_bytes":2}),
    ([("created",1),("created",2)],{"limit":1}),
    ([("created",1)],{"max_total":1}),
])
def test_preflight(events,options):
    session=Session()
    with pytest.raises(ValueError):
        run(session,events,**options)
    assert not session.jobs

def test_empty_and_transaction_required():
    session=Session()
    assert run(session,[])["results"]==()
    session.active=False
    with pytest.raises(RuntimeError):
        run(session,[("created",1)])
