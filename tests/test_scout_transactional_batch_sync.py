import pytest
from contextlib import nullcontext
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.queue import Job,Queue
from pyweb.scout import MeiliEngine
from pyweb.scout_sync import SearchSync
from pyweb.scout_batch_sync import enqueue_batch

class BatchRecord(Model):
    __tablename__="scout_batch_sync_test"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_batch_validation_and_rollback():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    engine=MeiliEngine("https://search.example.test","test","demo",fields=["id"])
    queue=Queue(db)
    sync=SearchSync(queue,engine,BatchRecord,job="sync",scope=lambda:BatchRecord.id>0,
                    project=lambda r:{"id":str(r.id)},lock=lambda *args:nullcontext())
    try:
        with db.transaction() as s:
            with pytest.raises(ValueError):enqueue_batch(sync,s,[1,True])
            with pytest.raises(ValueError):enqueue_batch(sync,s,[1,1])
            assert s.scalar(select(Job)) is None
        # No preceding write: releasing the savepoint must not commit the jobs.
        with pytest.raises(RuntimeError):
            with db.transaction() as s:
                assert len(enqueue_batch(sync,s,[1,2]))==2
                raise RuntimeError("abort")
        with db.transaction() as s:assert s.scalar(select(Job)) is None
        # Also exercise a transaction that already contains a business write.
        with pytest.raises(RuntimeError):
            with db.transaction() as s:
                queue.dispatch("sync",{"id":9},session=s)
                assert len(enqueue_batch(sync,s,[1,2]))==2
                raise RuntimeError("abort")
        with db.transaction() as s:assert s.scalar(select(Job)) is None
        with db.transaction() as s:
            assert len(enqueue_batch(sync,s,[1,2]))==2
        with db.transaction() as s:assert len(list(s.scalars(select(Job))))==2
    finally:engine.close();db.engine.dispose()
