from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine,event
from sqlalchemy.orm import Session
from pyweb.queue_supervision import Worker
from pyweb.horizon_controls import compare_worker_states,worker_state_snapshot

A,B,C="a"*32,"b"*32,"c"*32
class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        Worker.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():yield s

@pytest.fixture
def db():
    db=DB()
    with db.transaction() as s:
        for identity,paused,expires in [(A,False,101),(B,True,101),(C,False,100)]:
            s.add(Worker(id=identity,state="idle",paused=paused,started=1,seen=1,expires=expires))
    yield db
    db.engine.dispose()

def test_mixed_transitions_single_update(db):
    statements=[]
    def record(conn,cursor,sql,*args):statements.append(sql)
    event.listen(db.engine,"before_cursor_execute",record)
    try:
        assert compare_worker_states(db,1,{A:(False,True),B:(True,False)},lambda *a:True,now=100)
    finally:event.remove(db.engine,"before_cursor_execute",record)
    assert len(statements)==1
    assert worker_state_snapshot(db,1,[A,B],lambda *a:True,now=100)=={A:True,B:False}

@pytest.mark.parametrize("changes",[{A:(False,True),B:(False,True)},{A:(False,True),C:(False,True)}])
def test_conflict_rollback(db,changes):
    assert not compare_worker_states(db,1,changes,lambda *a:True,now=100)
    assert worker_state_snapshot(db,1,[A,B],lambda *a:True,now=100)=={A:False,B:True}

def test_no_op_is_valid_conditional_transition(db):
    assert compare_worker_states(db,1,{A:(False,False),B:(True,True)},lambda *a:True,now=100)

def test_denial_precedes_transaction(db):
    before=db.calls
    with pytest.raises(PermissionError):
        compare_worker_states(db,1,{A:(False,True),B:(True,False)},lambda u,k,a:k==A,now=100)
    assert db.calls==before
