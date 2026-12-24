from dataclasses import FrozenInstanceError
import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_pending_reschedule import checked_schedule_preview,checked_schedule_apply

@pytest.fixture
def queue():
    db=Database("sqlite://");Job.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Job(id=i,name="mail",payload="{}",available=i*100,state="pending",attempts=0) for i in (1,2)])
    yield Queue(db)
    db.engine.dispose()

ROWS=[(1,100,110),(2,200,190)]
def preview(q,rows=ROWS,**opts):
    return checked_schedule_preview(q,rows,**{"actor":1,"authorize":lambda *a:True,**opts})
def apply(q,rows=ROWS,**opts):
    digest=preview(q,rows)["digest"]
    return checked_schedule_apply(q,rows,**{"actor":1,"authorize":lambda *a:True,"confirmed":True,"digest":digest,**opts})
def values(q):
    with q.db.transaction() as s:return [s.get(Job,i).available for i in (1,2)]

def test_atomic_apply(queue):
    assert preview(queue)["ready"] and apply(queue)
    assert values(queue)==[110,190]

def test_stale_plan_no_partial_updates(queue):
    with queue.db.transaction() as s:s.get(Job,2).available=201
    assert not apply(queue)
    assert values(queue)==[100,201]

def test_denied_job_no_partial_updates(queue):
    assert not apply(queue,authorize=lambda actor,row:row.id==1)
    assert values(queue)==[100,200]

def test_private_preview(queue):
    r=preview(queue,authorize=lambda *a:False)
    assert r["jobs"]==({"id":1,"eligible":False},{"id":2,"eligible":False})

def test_immutable_policy_input(queue):
    def policy(actor,row):
        with pytest.raises(FrozenInstanceError):row.available=0
        assert not hasattr(row,"payload")
        return True
    assert apply(queue,authorize=policy)

def test_digest_canonical_order(queue):
    assert preview(queue)["digest"]==preview(queue,list(reversed(ROWS)))["digest"]

def test_digest_mismatch(queue):
    with pytest.raises(ValueError):apply(queue,digest="0"*64)
    assert values(queue)==[100,200]

def test_limits(queue):
    with pytest.raises(ValueError):preview(queue,maximum_advance=9)
    with pytest.raises(ValueError):preview(queue,maximum_total=19)
    with pytest.raises(ValueError):preview(queue,[(1,100,2147483648)],maximum_delay=2147483648,maximum_total=2147483648)

def test_group_or_running_excluded(queue):
    with queue.db.transaction() as s:s.get(Job,2).state="running"
    assert not apply(queue)
    assert values(queue)==[100,200]

def test_confirmation_and_async_policy(queue):
    with pytest.raises(PermissionError):apply(queue,confirmed=1)
    async def policy(*args):return True
    with pytest.raises(TypeError):apply(queue,authorize=policy)
    assert values(queue)==[100,200]
