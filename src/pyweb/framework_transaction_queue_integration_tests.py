from contextlib import contextmanager
from .database import Database
from .queue import Job,Queue

@contextmanager
def queue_test_environment(*,max_attempts=3):
    db=Database("sqlite://")
    try:
        Job.__table__.create(db.engine)
        yield db,Queue(db,max_attempts=max_attempts)
    finally:
        db.engine.dispose()

def pending_jobs(queue):
    from sqlalchemy import select
    with queue.db.transaction() as session:
        return list(session.scalars(select(Job.id).where(Job.state=="pending").order_by(Job.id)))

def assert_rollback_dispatch(db,queue,name,payload):
    before=pending_jobs(queue)
    class IntentionalRollback(Exception):pass
    try:
        with db.transaction() as session:
            queue.dispatch(name,payload,session=session)
            raise IntentionalRollback()
    except IntentionalRollback:pass
    if not (pending_jobs(queue)==before): raise AssertionError("Transactional dispatch escaped rollback")
