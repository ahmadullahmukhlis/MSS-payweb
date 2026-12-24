from contextlib import contextmanager
from types import SimpleNamespace
import sqlite3
import pytest
from sqlalchemy.exc import OperationalError
from pyweb.database_sqlite_busy_retry import SQLiteRetryPolicy,sqlite_busy,run_sqlite_retry

def failure(code=5,invalidated=False):
    error=sqlite3.OperationalError("private")
    error.sqlite_errorcode=code
    return OperationalError("private SQL",{},error,connection_invalidated=invalidated)

class DB:
    def __init__(self,dialect="sqlite"):
        self.engine=SimpleNamespace(dialect=SimpleNamespace(name=dialect))
        self.opens=self.commits=self.rollbacks=0
    @contextmanager
    def transaction(self):
        self.opens+=1
        try:yield self.opens
        except BaseException:
            self.rollbacks+=1
            raise
        else:self.commits+=1

def test_busy_family_only():
    assert sqlite_busy(failure(5))
    assert sqlite_busy(failure(517))
    assert not sqlite_busy(failure(6))
    assert not sqlite_busy(failure(5,True))
    assert not sqlite_busy(ValueError())

def test_policy_validation():
    for options in ({"attempts":True},{"base":float("nan")},{"maximum_wait":-1}):
        with pytest.raises(ValueError):SQLiteRetryPolicy(**options)

def test_schedule_cap():
    assert SQLiteRetryPolicy(5,.25,.5,10).schedule()==(.25,.5,.5,.5)

def test_schedule_budget():
    assert SQLiteRetryPolicy(5,.25,.5,.75).schedule()==(.25,.5)

def test_retry_fresh_transaction():
    db=DB();waits=[]
    def operation(session,hooks):
        if session==1:raise failure()
        return session
    result=run_sqlite_retry(db,operation,sleep=waits.append)
    assert result["value"]==2 and db.rollbacks==1 and db.commits==1
    assert waits==[.05] and result["attempts"]==2

def test_exhaustion_preserves_error():
    db=DB();err=failure()
    def operation(*args):raise err
    with pytest.raises(OperationalError) as e:
        run_sqlite_retry(db,operation,policy=SQLiteRetryPolicy(maximum_wait=0),sleep=lambda _:None)
    assert e.value is err and db.opens==1

def test_failed_attempt_hooks_discarded():
    db=DB();calls=[];registries=[]
    def operation(session,hooks):
        registries.append(hooks)
        hooks.register("send",lambda:calls.append(session))
        if session==1:raise failure()
    run_sqlite_retry(db,operation,sleep=lambda _:None)
    assert calls==[2]
    with pytest.raises(RuntimeError):registries[0].execute()

def test_post_commit_error_not_retried():
    db=DB()
    def operation(session,hooks):
        def effect():raise failure()
        hooks.register("send",effect)
    with pytest.raises(ExceptionGroup):
        run_sqlite_retry(db,operation,sleep=lambda _:None)
    assert db.opens==db.commits==1

def test_observer_detached_and_private():
    db=DB()
    def operation(session,hooks):
        if session==1:raise failure()
    result=run_sqlite_retry(db,operation,sleep=lambda _:None,observe=lambda r:r.clear())
    assert result["retries"]==({"attempt":1,"reason":"sqlite_busy","delay":.05},)

def test_wrong_dialect_and_lock_not_retried():
    with pytest.raises(NotImplementedError):run_sqlite_retry(DB("postgresql"),lambda *a:None)
    db=DB()
    def operation(*args):raise failure(6)
    with pytest.raises(OperationalError):run_sqlite_retry(db,operation,sleep=lambda _:None)
    assert db.opens==1
