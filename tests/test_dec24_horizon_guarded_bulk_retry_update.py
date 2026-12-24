from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine,event
from sqlalchemy.orm import Session
from pyweb.queue import Queue,Job
from pyweb.horizon_batch_retry import retry_conditional,retry_failed_jobs

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        Job.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():yield s

@pytest.fixture
def queue():
    db=DB()
    q=Queue(db)
    q.register("a",lambda p:p)
    with db.transaction() as s:
        for i in (1,2,3):
            s.add(Job(id=i,name="a",payload="{}",state="failed",available=0,attempts=i))
    yield q
    db.engine.dispose()

def test_conditional_retry_one_update(queue):
    seen=[]
    def observe(conn,cursor,stmt,*args):seen.append(stmt)
    event.listen(queue.db.engine,"before_cursor_execute",observe)
    try:
        assert retry_conditional(queue,1,{1:1,2:2,3:3},lambda *a:True,now=100,delay=20)=={
            "retried":[1,2,3],"available":120}
    finally:event.remove(queue.db.engine,"before_cursor_execute",observe)
    assert len([s for s in seen if s.lstrip().upper().startswith("UPDATE")])==1
    with queue.db.transaction() as s:
        assert all(s.get(Job,i).available==120 and s.get(Job,i).attempts==0 for i in (1,2,3))

def test_stale_attempt_preserves_entire_batch(queue):
    with pytest.raises(RuntimeError):
        retry_conditional(queue,1,{1:1,2:0},lambda *a:True,now=100)
    with queue.db.transaction() as s:assert s.get(Job,1).state=="failed"

def test_legacy_retry_rejects_async_authorizer(queue):
    async def authorize(*args):return True
    with pytest.raises(TypeError):retry_failed_jobs(queue,1,[1],authorize,now=100)
    with queue.db.transaction() as s:assert s.get(Job,1).state=="failed"

def test_invalid_timestamp(queue):
    with pytest.raises(ValueError):retry_failed_jobs(queue,1,[1],lambda *a:True,now=2**31)
