import sqlite3
from types import SimpleNamespace
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker
from pyweb.database_transaction_retry_classification import (
    sqlite_retry_reason, retry_decision_for_dialect, retry_policy_document,
    retry_policy_decision, run_policy_transaction,
)


def failure(code, *, invalid=False):
    original=sqlite3.OperationalError("database contention")
    original.sqlite_errorcode=code
    return OperationalError("statement", {}, original, connection_invalidated=invalid)


@pytest.mark.parametrize("code",[sqlite3.SQLITE_BUSY,sqlite3.SQLITE_BUSY_RECOVERY,
    sqlite3.SQLITE_BUSY_SNAPSHOT])
def test_busy_family_opt_in(code):
    error=failure(code)
    assert sqlite_retry_reason(error) is None
    assert sqlite_retry_reason(error,retry_lock_unavailable=True)=="lock_unavailable"
    assert retry_decision_for_dialect(error,"sqlite",attempt=1,max_attempts=2,
        retry_lock_unavailable=True)["retry"]


@pytest.mark.parametrize("code",[sqlite3.SQLITE_LOCKED,sqlite3.SQLITE_IOERR,
    sqlite3.SQLITE_CONSTRAINT,sqlite3.SQLITE_READONLY])
def test_nonbusy_errors_not_retried(code):
    assert sqlite_retry_reason(failure(code),retry_lock_unavailable=True) is None


def test_connection_loss_and_attempt_budget():
    assert sqlite_retry_reason(failure(sqlite3.SQLITE_BUSY,invalid=True),
        retry_lock_unavailable=True) is None
    policy=retry_policy_document(attempts=2,retry_lock_unavailable=True,maximum_wait=0)
    assert not retry_policy_decision(failure(sqlite3.SQLITE_BUSY),"sqlite",policy,attempt=1)["retry"]
    assert not retry_decision_for_dialect(failure(sqlite3.SQLITE_BUSY),"sqlite",
        attempt=2,max_attempts=2,retry_lock_unavailable=True)["retry"]


def test_real_sqlite_contention_retries_fresh_transaction(tmp_path):
    path=tmp_path/"contention.sqlite3"
    engine=create_engine("sqlite:///"+str(path),connect_args={"timeout":0})
    db=SimpleNamespace(engine=engine,transaction=sessionmaker(bind=engine).begin)
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE entries (id INTEGER PRIMARY KEY)"))
    lock=sqlite3.connect(path,timeout=0)
    sessions=[]
    observations=[]
    try:
        lock.execute("BEGIN IMMEDIATE")
        def operation(session):
            sessions.append(session)
            session.execute(text("INSERT INTO entries (id) VALUES (1)"))
            return "committed"
        def release(_delay):
            lock.rollback()
        policy=retry_policy_document(attempts=2,retry_lock_unavailable=True)
        assert run_policy_transaction(db,operation,policy,sleep=release,
            on_retry=observations.append)=="committed"
        assert len(sessions)==2 and sessions[0] is not sessions[1]
        assert observations[0]["reason"]=="lock_unavailable"
        with engine.connect() as conn:
            assert conn.scalar(text("SELECT COUNT(*) FROM entries"))==1
    finally:
        lock.close()
        engine.dispose()
