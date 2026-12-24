import pytest
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from pyweb.database_session_after_rollback import RollbackObservation,rollback_observed_transaction

@pytest.fixture
def session():
    engine=create_engine("sqlite://")
    with engine.begin() as c:c.execute(text("CREATE TABLE records (id INTEGER PRIMARY KEY)"))
    with Session(engine) as s:yield s
    engine.dispose()

def fail(s):
    s.execute(text("INSERT INTO records VALUES (1)"))
    raise ValueError("operation failed")

def test_legacy_error_runs_callbacks(session):
    calls=[]
    with pytest.raises(ValueError,match="operation failed"):
        rollback_observed_transaction(session,fail,[lambda:calls.append(1)])
    assert calls==[1]
    assert session.scalar(text("SELECT count(*) FROM records"))==0

def test_success_does_not_notify(session):
    o=RollbackObservation(session,[lambda:pytest.fail("unexpected rollback")])
    assert o.run(lambda s:3)==3
    assert o.completed and not o.summary()["rolled_back"]

def test_failure_retains_report(session):
    calls=[]
    o=RollbackObservation(session,[lambda:calls.append(1)])
    with pytest.raises(ValueError):o.run(fail)
    assert o.completed and o.require_rollback()["callbacks"]==1 and calls==[1]

def test_callback_failure_does_not_mask_operation(session):
    def broken():raise RuntimeError("private")
    o=RollbackObservation(session,[broken])
    with pytest.raises(ValueError,match="operation failed"):o.run(fail)
    assert o.summary()["failed"]==(0,)
    assert "private" not in str(o.report)

def test_all_callbacks_attempted(session):
    calls=[]
    def broken():raise RuntimeError()
    o=RollbackObservation(session,[broken,lambda:calls.append(1)])
    with pytest.raises(ValueError):o.run(fail)
    assert calls==[1]

def test_retry_requires_confirmation(session):
    calls=[]
    def callback():
        calls.append(1)
        if len(calls)==1:raise RuntimeError()
    o=RollbackObservation(session,[callback])
    with pytest.raises(ValueError):o.run(fail)
    with pytest.raises(PermissionError):o.retry_failed()
    assert o.retry_failed(confirmed=True)==({"index":0,"ok":True},)

def test_active_transaction_rejected(session):
    o=RollbackObservation(session,[lambda:None])
    with session.begin():
        with pytest.raises(RuntimeError):o.run(lambda s:1)

def test_observer_single_use(session):
    o=RollbackObservation(session,[lambda:None])
    o.run(lambda s:1)
    with pytest.raises(RuntimeError):o.run(lambda s:2)

def test_nested_rollback_not_root(session):
    calls=[]
    o=RollbackObservation(session,[lambda:calls.append(1)])
    def work(s):
        with s.begin_nested() as nested:
            s.execute(text("INSERT INTO records VALUES (1)"))
            nested.rollback()
    o.run(work)
    assert calls==[] and not o.summary()["rolled_back"]

def test_async_operation_rejected(session):
    o=RollbackObservation(session,[lambda:None])
    async def work(s):return 1
    with pytest.raises(TypeError):o.run(work)
    assert o.completed
