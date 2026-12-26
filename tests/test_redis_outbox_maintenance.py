from unittest.mock import Mock
import pytest
from pyweb.database import Database
from pyweb.redis_job_queue import RedisQueue
from pyweb.redis_queue_outbox import RedisOutbox,RedisOutboxEntry
from pyweb.redis_outbox_maintenance import CleanupEntry,outbox_inventory,outbox_counts,review_cleanup,apply_cleanup

def allow(*args):return True

@pytest.fixture
def setup():
    db=Database("sqlite://")
    RedisOutboxEntry.__table__.create(db.engine)
    backend=Mock();backend.eval.return_value=1
    q=RedisQueue(backend);q.register("mail",lambda *a:None)
    o=RedisOutbox(db,q)
    with db.transaction() as s:
        a=o.enqueue(s,"mail",{"private":1})
        b=o.enqueue(s,"mail",{"private":2})
    delivered=o.drain(actor=1,authorize=allow,confirmed=True)["items"]
    entries=[CleanupEntry(row["id"],row["job_id"]) for row in delivered]
    with db.transaction() as s:pending=o.enqueue(s,"mail")
    yield o,backend,entries,pending
    db.engine.dispose()

def test_inventory_private(setup):
    o,b,entries,pending=setup
    page=outbox_inventory(o,1,allow)
    assert page["items"][0]["id"]==pending
    assert set(page["items"][0])=={"id","name","delivered","job_id"}

def test_delivered_pagination(setup):
    o,b,entries,pending=setup
    first=outbox_inventory(o,1,allow,delivered=True,limit=1)
    second=outbox_inventory(o,1,allow,delivered=True,limit=1,after=first["next_after"])
    assert {first["items"][0]["id"],second["items"][0]["id"]}=={e.id for e in entries}
    assert second["next_after"] is None

def test_counts(setup):
    o,*_=setup
    assert outbox_counts(o,1,allow)=={"pending":1,"delivered":2,"total":3}

def test_review_and_cleanup(setup):
    o,b,entries,pending=setup
    b.reset_mock()
    review=review_cleanup(o,1,allow,entries)
    assert review["ready"] and review["count"]==2
    assert apply_cleanup(o,1,allow,entries,digest=review["digest"],confirmed=True)=={"deleted":2,"conflict":False}
    assert o.status(pending) is not None
    b.eval.assert_not_called()

def test_atomic_conflict(setup):
    o,b,entries,pending=setup
    rows=[entries[0],CleanupEntry(pending,"0"*32)]
    review=review_cleanup(o,1,allow,rows)
    assert not review["ready"]
    assert apply_cleanup(o,1,allow,rows,digest=review["digest"],confirmed=True)["conflict"]
    assert o.status(entries[0].id) is not None

def test_confirmation(setup):
    o,b,entries,_=setup
    with pytest.raises(PermissionError):apply_cleanup(o,1,allow,entries,digest="",confirmed=1)

def test_digest_binds_entries(setup):
    o,b,entries,_=setup
    d=review_cleanup(o,1,allow,entries)["digest"]
    with pytest.raises(ValueError):apply_cleanup(o,1,allow,entries[:1],digest=d,confirmed=True)

def test_queue_isolation(setup):
    o,b,entries,_=setup
    other=RedisOutbox(o.db,RedisQueue(b,"other"))
    assert not review_cleanup(other,1,allow,entries)["ready"]
    assert outbox_counts(other,1,allow)["total"]==0

def test_policy(setup):
    o,b,entries,_=setup
    with pytest.raises(PermissionError):review_cleanup(o,1,lambda *a:False,entries)
    with pytest.raises(PermissionError):outbox_inventory(o,1,lambda *a:False)

def test_duplicate_and_bounds(setup):
    o,b,entries,_=setup
    with pytest.raises(ValueError):review_cleanup(o,1,allow,[entries[0]]*2)
    with pytest.raises(ValueError):outbox_inventory(o,1,allow,limit=True)
