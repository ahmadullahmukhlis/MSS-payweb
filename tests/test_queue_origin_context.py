import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from pyweb import request_context
from pyweb.queue import Queue, Job
from pyweb.queue_origin_context import ContextJobs


class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        Job.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as session, session.begin():
            yield session


def test_dispatch_and_worker_isolation():
    db=DB()
    queue=Queue(db)
    jobs=ContextJobs(queue)
    calls=[]
    jobs.register("contextual",lambda value:calls.append((value,request_context.snapshot())))
    with request_context.isolated(request_id="request-1",principal="secret",trace_id="trace-1"):
        job_id=jobs.dispatch("contextual",{"value":1})
    with db.transaction() as session:
        row=session.get(Job,job_id)
        assert "secret" not in row.payload
        import json
        envelope=json.loads(row.payload)
    with request_context.isolated(request_id="worker",principal="worker-principal"):
        queue.handlers["contextual"](envelope)
        assert request_context.snapshot()=={"request_id":"worker","principal":"worker-principal"}
    assert calls==[({"value":1},{"job_origin_request_id":"request-1","job_origin_trace_id":"trace-1"})]


def test_restore_after_handler_failure():
    queue=Queue(DB())
    jobs=ContextJobs(queue)
    def fail(payload,context):
        assert context=="lease-context"
        assert request_context.get("job_origin_request_id")=="r"
        raise RuntimeError("failed")
    jobs.register("contextual",fail,with_context=True)
    with request_context.isolated(request_id="r"):
        with pytest.raises(RuntimeError):
            queue.handlers["contextual"](jobs.prepare(None),"lease-context")
        assert request_context.snapshot()=={"request_id":"r"}
    assert queue.handler_catalog()["contextual"]["with_context"]


def test_revalidation_and_budget():
    queue=Queue(DB())
    jobs=ContextJobs(queue,max_bytes=128)
    jobs.register("contextual",lambda value:value)
    with pytest.raises(ValueError):
        jobs.prepare("x"*200)
    with request_context.isolated(request_id="bad\nvalue"):
        with pytest.raises(ValueError):
            jobs.prepare(None)
    with pytest.raises(ValueError):
        queue.handlers["contextual"]({"version":1,"origin":{"principal":"admin"},"payload":None})
    with pytest.raises(ValueError):
        jobs.register("contextual",lambda x:x)


def test_transaction_rollback():
    db=DB()
    queue=Queue(db)
    jobs=ContextJobs(queue)
    jobs.register("contextual",lambda value:value)
    with pytest.raises(RuntimeError):
        with db.transaction() as session:
            jobs.dispatch("contextual",1,delay=10,session=session)
            raise RuntimeError("rollback")
    with db.transaction() as session:
        assert session.scalars(select(Job)).all()==[]
