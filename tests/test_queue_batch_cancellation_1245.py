from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
import pytest
from pyweb.queue import Queue,Job

def test_batch_cancellation_preserves_running_and_group_jobs():
    engine=create_engine("sqlite://")
    Job.__table__.create(engine)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as session,session.begin():yield session
    db=DB()
    with db.transaction() as session:
        for id,state,group in [(1,"pending",None),(2,"running",None),(3,"pending","group"),(4,"pending",None)]:
            session.add(Job(id=id,name="job",payload="null",state=state,available=0,group_id=group))
    queue=Queue(db)
    with pytest.raises(ValueError):queue.cancel_many([1,True])
    assert queue.cancel_many([1,2,3,4,5])==2
    assert [queue.status(i)["state"] for i in range(1,5)]==["cancelled","running","pending","cancelled"]
    engine.dispose()
