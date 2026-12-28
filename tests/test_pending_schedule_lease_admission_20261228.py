import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb import queue_pending_reschedule as m

@pytest.fixture
def queue():
    db=Database("sqlite://");Job.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Job(id=1,name="a",payload="null",available=10,state="pending"),Job(id=2,name="a",payload="null",available=10,state="pending",lease_until=20,lease_token="lease")])
    yield Queue(db)
    db.engine.dispose()

def test_checked_preview_excludes_leased_pending_jobs(queue):
    preview=m.checked_schedule_preview(queue,[(1,10,20),(2,10,20)],actor=1,authorize=lambda *_:True)
    assert preview["jobs"]==({"id":1,"eligible":True},{"id":2,"eligible":False})
    assert not preview["ready"]
    assert not m.checked_schedule_apply(queue,[(1,10,20),(2,10,20)],actor=1,authorize=lambda *_:True,confirmed=True,digest=preview["digest"])
    with queue.db.transaction() as s:assert s.get(Job,1).available==10

def test_portable_timestamp_limits(queue):
    for value in (2147483648,-1):
        with pytest.raises(ValueError):m.reschedule(queue,1,value,actor=1,authorize=lambda *_:True)
    with pytest.raises(ValueError):m.validate_schedule(1,2147483648)

def test_malformed_plan_rows():
    for rows in ([1],[(1,2,3,4)]):
        with pytest.raises(ValueError):m.schedule_change_plan(rows)
    with pytest.raises(ValueError):m.validate_batch([1])

def test_invalid_checkpoint_and_digest():
    with pytest.raises(ValueError):m.schedule_plan_verify([(1,10,20)],"é"*64)
    with pytest.raises(ValueError):m.schedule_plan_restore({"items":[{}]*101,"digest":"0"*64})

def test_clock_admission():
    for clock in (None,lambda:float("inf"),lambda:10**500):
        with pytest.raises(ValueError):m.schedule_delay(1,clock=clock)
