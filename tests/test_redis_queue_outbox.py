from unittest.mock import Mock
import pytest
from pyweb.database import Database
from pyweb.redis_job_queue import RedisQueue
from pyweb.redis_queue_outbox import RedisOutbox,RedisOutboxEntry

@pytest.fixture
def service():
    db=Database("sqlite://")
    RedisOutboxEntry.__table__.create(db.engine)
    c=Mock();c.eval.return_value=1
    q=RedisQueue(c);q.register("mail",lambda *a:None)
    yield RedisOutbox(db,q),c
    db.engine.dispose()

def stage(o):
    with o.db.transaction() as s:return o.enqueue(s,"mail",{"x":1},delay=5)

def drain(o,**options):
    return o.drain(**{"actor":1,"authorize":lambda *a:True,"confirmed":True,**options})

def test_enqueue_does_not_contact_redis(service):
    o,c=service;i=stage(o)
    assert o.pending()==1 and not o.status(i)["delivered"]
    c.eval.assert_not_called()

def test_business_rollback(service):
    o,c=service
    with pytest.raises(RuntimeError):
        with o.db.transaction() as s:
            o.enqueue(s,"mail")
            raise RuntimeError("rollback")
    assert o.pending()==0
    c.eval.assert_not_called()

def test_confirmed_drain(service):
    o,c=service;i=stage(o)
    result=drain(o)
    assert result["delivered"]==1 and result["items"][0]["id"]==i
    assert o.status(i)["delivered"] and o.pending()==0
    assert drain(o)["delivered"]==0
    c.eval.assert_called_once()

def test_replay_receipt(service):
    o,c=service;i=stage(o);c.eval.return_value=2
    assert not drain(o)["items"][0]["created"]
    assert o.status(i)["delivered"]

def test_unknown_backend_leaves_pending(service):
    o,c=service;i=stage(o)
    c.eval.side_effect=RuntimeError("unknown")
    with pytest.raises(RuntimeError):drain(o)
    assert not o.status(i)["delivered"]
    args=c.eval.call_args.args
    c.eval.side_effect=None;c.eval.return_value=2
    assert drain(o)["delivered"]==1
    assert c.eval.call_args.args==args

def test_authorization_preflight(service):
    o,c=service;stage(o);stage(o)
    with pytest.raises(PermissionError):drain(o,authorize=Mock(side_effect=[True,False]))
    assert o.pending()==2
    c.eval.assert_not_called()

def test_confirmation(service):
    o,c=service;stage(o)
    with pytest.raises(PermissionError):drain(o,confirmed=1)
    c.eval.assert_not_called()

def test_queue_isolation(service):
    o,c=service;i=stage(o)
    other=RedisOutbox(o.db,RedisQueue(c,"other"))
    assert other.pending()==0 and other.status(i) is None
    assert drain(other)["delivered"]==0
    c.eval.assert_not_called()

def test_configuration_drift(service):
    o,c=service;stage(o);o.queue.max_attempts=5
    with pytest.raises(ValueError):drain(o)
    c.eval.assert_not_called()

def test_schema_template_matches_model():
    from importlib.resources import files
    from sqlalchemy import create_engine,inspect
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    source=files("pyweb").joinpath("templates","application","database","migrations","0017_redis_job_outbox.py.tmpl").read_text()
    scope={};exec(compile(source,"migration","exec"),scope)
    e=create_engine("sqlite://")
    try:
        with e.begin() as conn:
            op=Operations(MigrationContext.configure(conn));scope["upgrade"](op)
            info=inspect(conn)
            assert {c["name"]:c["nullable"] for c in info.get_columns(RedisOutboxEntry.__tablename__)}=={c.name:c.nullable for c in RedisOutboxEntry.__table__.columns}
            scope["downgrade"](op)
            assert not info.get_table_names() or not inspect(conn).get_table_names()
    finally:e.dispose()
