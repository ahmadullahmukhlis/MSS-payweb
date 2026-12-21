import pytest
from types import SimpleNamespace as N
from contextlib import contextmanager
from pyweb.database_migration_transaction_lock import *
class Session:
    def __init__(self,ok=True):self.ok=ok
    def in_transaction(self):return True
    def get_bind(self):return N(dialect=N(name="postgresql"))
    def scalar(self,*args):return self.ok
class DB:
    engine=N(dialect=N(name="postgresql"))
    def __init__(self,states=(True,)):self.states=iter(states)
    @contextmanager
    def transaction(self):yield Session(next(self.states))
def test_policy():
    with pytest.raises(ValueError):migration_retry_policy(attempts=0)
def test_supported():assert migration_lock_supported(DB())
def test_try():assert migration_try_lock(Session(),1)
def test_scope():
    with pytest.raises(MigrationLockUnavailable):
        with migration_lock_scope(DB([False]),"app",["schema"]):pass
def test_retry():
    waits=[];assert migration_retry_execute(DB([False,True]),"app",["schema"],lambda s:1,pause=waits.append)==1
    assert len(waits)==1
def test_steps():assert migration_verified_steps(DB(),"app",[("schema",lambda _:1)],lambda *_:True)==(("schema",1),)
def test_dependency():
    g=migration_lock_dependency(DB(),"app",["schema"])();assert isinstance(next(g),Session);g.close()
def test_checked():
    with pytest.raises(PermissionError):migration_lock_checked(DB(),"app",["schema"],lambda _:1,lambda *_:False,actor=1)
def test_inventory():assert migration_lock_inventory("app",["schema"])["count"]==1
def test_available():assert migration_lock_require_available(DB(),"app",["schema"])["count"]==1
