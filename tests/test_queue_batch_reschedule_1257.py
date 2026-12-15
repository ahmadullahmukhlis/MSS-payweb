from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
import pytest
from pyweb.queue import Queue,Job

def test_reschedule_many_excludes_running_and_group_members(monkeypatch):
    monkeypatch.setattr("pyweb.queue.time.time",lambda:100)
    engine=create_engine("sqlite://")
    Job.__table__.create(engine)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as session,session.begin():yield session
    db=DB()
    with db.transaction() as session:
        for id,state,group in [(1,"pending",None),(2,"running",None),(3,"pending","group")]:
            session.add(Job(id=id,name="job",payload="null",state=state,available=0,group_id=group))
    queue=Queue(db)
    assert queue.reschedule_many([1,2,3],60)==1
    assert [queue.status(i)["available"] for i in (1,2,3)]==[160,0,0]
    with pytest.raises(ValueError):queue.reschedule_many([1,1],60)
    engine.dispose()
