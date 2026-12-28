import pytest
from sqlalchemy import event
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_pending_reschedule import schedule_snapshot_preview,schedule_snapshot_apply

@pytest.fixture
def queue(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"queue.db"))
    Job.__table__.create(db.engine)
    with db.transaction() as s:
        for identity in range(1,4):
            s.add(Job(id=identity,name="work",payload='{"secret":"private"}',state="pending",available=100,attempts=0))
    yield Queue(db)
    db.engine.dispose()

def test_single_read_and_grouped_write(queue):
    statements=[]
    def observe(conn,cursor,statement,parameters,context,executemany):
        if context.execution_options.get("_pyweb_internal_sqlite_begin") is True and statement.strip().upper() in ("BEGIN","BEGIN IMMEDIATE","BEGIN EXCLUSIVE","BEGIN DEFERRED"):
            return
        statements.append(statement)
    event.listen(queue.db.engine,"before_cursor_execute",observe)
    def policy(actor,row):
        assert set(row)=={"id","name","available","attempts","target"}
        with pytest.raises(TypeError):row["target"]=0
        return True
    try:
        items=[(1,200),(2,200),(3,300)]
        preview=schedule_snapshot_preview(queue,items,actor=1,authorize=policy)
        assert len(statements)==1
        statements.clear()
        assert schedule_snapshot_apply(queue,items,actor=1,authorize=policy,expected=preview["digest"])==(1,2,3)
        assert len(statements)==3
    finally:event.remove(queue.db.engine,"before_cursor_execute",observe)
    with queue.db.transaction() as s:
        assert [s.get(Job,i).available for i in range(1,4)]==[200,200,300]

def test_stale_and_denied_plan_has_no_partial_updates(queue):
    items=[(1,200),(2,300)]
    policy=dict(actor=1,authorize=lambda *a:True)
    preview=schedule_snapshot_preview(queue,items,**policy)
    with queue.db.transaction() as s:s.get(Job,2).attempts=1
    with pytest.raises(RuntimeError):
        schedule_snapshot_apply(queue,items,expected=preview["digest"],**policy)
    with pytest.raises(PermissionError):
        schedule_snapshot_preview(queue,items,actor=1,authorize=lambda a,r:r["id"]==1)
    with queue.db.transaction() as s:assert s.get(Job,1).available==100

def test_concurrent_change_during_authorization_rolls_back(queue):
    items=[(1,200),(2,300)]
    preview=schedule_snapshot_preview(queue,items,actor=1,authorize=lambda *a:True)
    def policy(actor,row):
        if row["id"]==2:
            with queue.db.transaction() as s:s.get(Job,2).available=999
        return True
    with pytest.raises(RuntimeError):
        schedule_snapshot_apply(queue,items,actor=1,authorize=policy,expected=preview["digest"])
    with queue.db.transaction() as s:
        assert s.get(Job,1).available==100
        assert s.get(Job,2).available==999

def test_missing_or_leased_jobs_rejected_before_policy(queue):
    with queue.db.transaction() as s:s.get(Job,2).lease_token="active"
    with pytest.raises(LookupError):
        schedule_snapshot_preview(queue,[(1,200),(2,300)],actor=1,authorize=lambda *a:pytest.fail("policy"))
