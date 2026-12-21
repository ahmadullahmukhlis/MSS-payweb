import pytest
from contextlib import contextmanager
from pyweb.database_transaction_after_commit_hooks import CommitCallbacks as C,keyed_commit_transaction,run_commit_transaction
class DB:
    @contextmanager
    def transaction(self):
        yield "session"
def test_register():
    c=C();assert c.register("a",lambda:1)=="a"
def test_many():
    c=C()
    with pytest.raises(ValueError): c.register_many([("a",lambda:1),("a",lambda:2)])
    assert c.pending()==()
def test_cancel():
    c=C();c.register("a",lambda:1);assert c.cancel("a") and not c.cancel("a")
def test_pending():
    c=C();c.register("a",lambda:1);assert c.pending()==("a",)
def test_remaining():
    c=C(1);c.register("a",lambda:1);assert c.remaining()==0
def test_call():
    c=C();c.defer_call("a",pow,2,3);assert c.execute()==(8,)
def test_discard():
    c=C();c.register("a",lambda:pytest.fail("called"));c.discard()
    with pytest.raises(RuntimeError): c.execute()
def test_execute():
    c=C();c.register("a",lambda:1);assert c.execute()==(1,)
    with pytest.raises(RuntimeError): c.execute()
def test_scope():
    calls=[]
    with pytest.raises(ValueError):
        with keyed_commit_transaction(DB()) as (_,hooks):
            hooks.register("a",lambda:calls.append(1));raise ValueError
    assert calls==[]
def test_run():
    calls=[]
    def work(session,hooks):
        hooks.register("a",lambda:calls.append(session));return 42
    assert run_commit_transaction(DB(),work)==42 and calls==["session"]
