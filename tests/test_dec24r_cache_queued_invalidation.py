import json
import pytest
from sqlalchemy import select
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.cache_queued_invalidation import QueuedInvalidation,QueuedInvalidationError

class Cache:
    def __init__(self):
        self.calls=[]
        self.fail=False
    def forget(self,key):
        self.calls.append(key)
        if self.fail and key=="a":raise OSError("private error")

def setup():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    cache=Cache()
    q=Queue(db)
    service=QueuedInvalidation(q,{"default":cache}).register()
    return db,cache,q,service

def dispatch(service,s,keys,policy=lambda *a:True):
    return service.dispatch(s,"default",keys,actor="operator",authorize=policy)

def test_commit_and_rollback():
    db,cache,q,service=setup()
    with pytest.raises(RuntimeError):
        with db.transaction() as s:
            dispatch(service,s,["a"])
            raise RuntimeError("rollback")
    with db.transaction() as s:
        assert s.scalar(select(Job.id)) is None
        dispatch(service,s,["a","b","a"])
        assert cache.calls==[]
    with db.transaction() as s:
        payload=json.loads(s.scalar(select(Job.payload)))
    assert q.handlers[service.job_name](payload)=={"invalidated":2}
    assert cache.calls==["a","b"]

def test_worker_retry_and_private_failure():
    db,cache,q,service=setup()
    payload={"cache":"default","keys":["a","b"]}
    cache.fail=True
    with pytest.raises(QueuedInvalidationError,match="incomplete"):service.handler(payload)
    assert cache.calls==["a","b"]
    cache.fail=False
    assert service.handler(payload)=={"invalidated":2}
    assert cache.calls==["a","b","a","b"]

def test_policy_and_worker_preflight():
    db,cache,q,service=setup()
    with db.transaction() as s:
        with pytest.raises(PermissionError):dispatch(service,s,["a","b"],lambda a,c,k:k=="a")
        assert s.scalar(select(Job.id)) is None
    with pytest.raises(ValueError):service.handler({"cache":"default","keys":["a","bad\n"]})
    assert cache.calls==[]
    with pytest.raises(ValueError):service.register()
    other=Database("sqlite://")
    with other.transaction() as s:
        with pytest.raises(RuntimeError):dispatch(service,s,["a"])
