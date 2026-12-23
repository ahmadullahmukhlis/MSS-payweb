import pytest
from unittest.mock import Mock
from pyweb import database_read_replica as m
def db():
    x=Mock();x.engine.dialect.name='postgresql';return x
def router():
    return m.ReplicaRouter(db(),{'r1':db(),'r2':db()})

def test_init():
    with pytest.raises(ValueError):m.ReplicaRouter(db(),{'primary':db()})

def test_scope():
    r=router()
    with r.scope():assert r._state.get() is False
    assert r._state.get() is None

def test_pin_primary():
    r=router()
    with r.scope():r.pin_primary();assert r.choose()[0]=='primary'

def test_choose():
    r=router()
    with r.scope():assert [r.choose()[0],r.choose()[0]]==['r1','r2']

def test_set_replica_health():
    r=router();r.set_replica_health('r1',False)
    with r.scope():assert r.choose()[0]=='r2'

def test_health():
    r=router();assert r.health()=={'r1':True,'r2':True}

def test_write():
    from contextlib import contextmanager
    r=router()
    @contextmanager
    def tx():yield 'session'
    r.primary.transaction.side_effect=tx
    with r.scope():assert r.write(lambda s:7)==7 and r.choose()[0]=='primary'

def test_read_rows():
    from unittest.mock import patch
    r=router()
    with patch.object(m,'readonly_rows',return_value=[{'id':1}]) as read:
        with r.scope():assert r.read_rows('stmt')==[{'id':1}]
        assert read.call_args.args[0] is r.replicas['r1']

def test_read_scalar():
    from unittest.mock import patch
    r=router()
    with patch.object(m,'readonly_scalar',return_value=1):assert r.read_scalar('stmt')==1

def test_read_transaction():
    from unittest.mock import patch
    r=router()
    with patch.object(m,'readonly_transaction',return_value='ctx') as read:assert r.read_transaction(consistent=True)=='ctx' and read.call_args.args[0] is r.primary
