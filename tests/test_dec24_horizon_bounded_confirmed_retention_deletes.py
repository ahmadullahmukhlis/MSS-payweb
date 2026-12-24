from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine,select,event
from sqlalchemy.orm import Session
from pyweb.queue_history import QueueAttempt
from pyweb.horizon_history_retention import retention_preview,retention_digest,retention_apply

W="a"*32
class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        QueueAttempt.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():yield s

@pytest.fixture
def db():
    db=DB()
    with db.transaction() as s:
        s.add_all([QueueAttempt(id=i,worker=W,outcome="done",minute=1,runtime_ms=1) for i in range(1,402)])
    yield db
    db.engine.dispose()

def plan(db):
    return retention_preview(db,1,lambda *a:True,workers=[W],days=1,now=172800)

def test_bounded_delete_statements(db):
    p=plan(db)
    calls=[]
    def observe(conn,cursor,statement,*args):calls.append(statement)
    event.listen(db.engine,"before_cursor_execute",observe)
    try:
        assert retention_apply(db,1,lambda *a:True,p,expected=retention_digest(p))["removed"]==401
    finally:event.remove(db.engine,"before_cursor_execute",observe)
    assert len(calls)==3

def test_late_conflict_rolls_back_earlier_chunks(db):
    p=plan(db)
    with db.transaction() as s:s.get(QueueAttempt,401).outcome="failed"
    with pytest.raises(RuntimeError,match="changed"):
        retention_apply(db,1,lambda *a:True,p,expected=retention_digest(p))
    with db.transaction() as s:
        assert len(list(s.scalars(select(QueueAttempt.id))))==401

def test_denial_preserves_rows(db):
    p=plan(db)
    with pytest.raises(PermissionError):retention_apply(db,1,lambda *a:False,p,expected=retention_digest(p))
    with db.transaction() as s:assert s.get(QueueAttempt,1) is not None
