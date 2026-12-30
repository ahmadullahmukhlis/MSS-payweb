import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job


@pytest.mark.parametrize("with_context",[False,True])
def test_unfinished_job_callbacks_do_not_succeed(with_context):
    db=Database("sqlite://")
    try:
        Job.__table__.create(db.engine)
        queue=Queue(db,max_attempts=1)
        async def unfinished(*args):
            return None
        queue.register("task",unfinished,with_context=with_context)
        job=queue.dispatch("task",{})
        assert queue.once()
        assert queue.job_state(job)=="failed"
    finally:db.dispose()
