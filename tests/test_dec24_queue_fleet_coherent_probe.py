from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.queue import Job
from pyweb.queue_worker_health_probe import probe_queue_fleet

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        Job.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():
            yield s

def queue(lease):
    db=DB()
    with db.transaction() as session:
        session.add(Job(name="job",payload="{}",state="running",available=1,lease_until=lease))
    return SimpleNamespace(db=db)

def test_one_clock_snapshot_and_per_queue_limits():
    ticks=[]
    def clock():
        ticks.append(100)
        return 100
    result=probe_queue_fleet({"a":queue(100),"b":queue(None)},limits={"a":1,"b":0},
                             actor="operator",authorize=lambda *a:True,clock=clock)
    assert ticks==[100]
    assert result["stamp"]==100
    assert result["unhealthy_queues"]==("b",)
    assert result["expired"]==1 and result["missing"]==1

def test_database_error_not_reported_healthy():
    class Broken:
        def transaction(self):
            raise OSError("db unavailable")
    result=probe_queue_fleet({"a":SimpleNamespace(db=Broken()),"b":queue(101)},
        limits={"a":0,"b":0},actor="u",authorize=lambda *a:True,clock=lambda:100)
    assert result["errors"]=={"a":"OSError"}
    assert result["unhealthy_queues"]==("a",)
    assert not result["healthy"]

def test_denial_precedes_clock_and_queries():
    with pytest.raises(PermissionError):
        probe_queue_fleet({"a":None,"b":None},limits={"a":0,"b":0},
                           actor="u",authorize=lambda a,n:n=="a",clock=lambda:pytest.fail("clock"))

def test_invalid_policy_before_authorization():
    with pytest.raises(ValueError):
        probe_queue_fleet({"a":None},limits={"a":True},actor="u",authorize=lambda *a:pytest.fail("authorized"))

def test_async_authorization_rejected():
    async def authorize(*args):
        return True
    with pytest.raises(TypeError):
        probe_queue_fleet({"a":None},limits={"a":0},actor="u",authorize=authorize)
