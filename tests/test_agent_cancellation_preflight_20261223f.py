import pytest
from unittest.mock import Mock
from pyweb import agent_run_cancel as m
def service():
    db=Mock()
    db.transaction.side_effect=AssertionError("Invalid cancellation must not access database")
    return m.AgentRuns(db)
def row(i='a'*32,t=1):return {'id':i,'updated':t}

def test_cancel_identity():
    assert m.cancel_identity('u','a'*32)==('u','a'*32)

def test_cancel_selection():
    with pytest.raises(ValueError):m.cancel_selection('u',['a'*32,'a'*32])

def test_cancel_plan():
    with pytest.raises(PermissionError):m.cancel_plan(service(),'u',['a'*32],actor=1,authorize=lambda *a:False)

def test_validate_cancel_plan():
    assert m.validate_cancel_plan('u',[row()])==(row(),)

def test_cancel_plan_digest():
    assert len(m.cancel_plan_digest('u',[row()]))==64

def test_cancel_plan_report():
    assert m.cancel_plan_report('u',[row()])['count']==1

def test_apply_cancel_plan():
    with pytest.raises(ValueError):m.apply_cancel_plan(service(),'u',[row()],actor=1,authorize=lambda *a:True,expected='bad')

def test_cancel_pending_batch():
    with pytest.raises(ValueError):m.cancel_pending_batch(service(),'u',[],actor=1,authorize=lambda *a:True)

def test_cancel_plan_before():
    assert m.cancel_plan_before('u',[row(t=2)],2)==()

def test_cancel_require_count():
    with pytest.raises(ValueError):m.cancel_require_count('u',[row()],2)


def test_cancel_plan_persisted_atomic_rollback():
    from pyweb.database import Database
    db=Database("sqlite://")
    m.AgentRun.__table__.create(db.engine)
    try:
        runs=m.AgentRuns(db)
        a,b,c="a"*32,"b"*32,"c"*32
        with db.transaction() as session:
            for identity,owner in ((a,"u"),(b,"u"),(c,"other")):
                session.add(m.AgentRun(id=identity,owner=owner,state="pending",updated=1))
        permit=lambda *args:True
        plan=m.cancel_plan(runs,"u",[b,a],actor=1,authorize=permit)
        assert plan==(row(a),row(b))
        with pytest.raises(LookupError):
            m.cancel_plan(runs,"u",[a,c],actor=1,authorize=permit)
        assert runs.claim("u",b)
        with pytest.raises(RuntimeError,match="Pending run changed"):
            m.apply_cancel_plan(runs,"u",plan,actor=1,authorize=permit,expected=m.cancel_plan_digest("u",plan))
        assert runs.get("u",a)["state"]=="pending"
        assert runs.get("u",b)["state"]=="running"
        assert runs.get("other",c)["state"]=="pending"
        assert m.cancel_pending_batch(runs,"u",[a],actor=1,authorize=permit)==1
        assert runs.get("u",a)["state"]=="failed"
    finally:
        db.dispose()
