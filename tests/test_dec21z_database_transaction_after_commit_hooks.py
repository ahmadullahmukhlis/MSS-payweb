import pytest
from pyweb.database import Database
from pyweb.database_transaction_after_commit_hooks import SavepointCommitHooks,savepoint_hook_transaction,run_savepoint_hooks
@pytest.fixture
def db():
    d=Database("sqlite://")
    try:yield d
    finally:d.dispose()
def test_defer(db):
    with savepoint_hook_transaction(db) as (_,h):assert h.defer("a",lambda:None)=="a"
def test_call(db):
    seen=[]
    with savepoint_hook_transaction(db) as (_,h):h.defer_call("a",seen.append,1)
    assert seen==[1]
def test_pending(db):
    with savepoint_hook_transaction(db) as (_,h):h.defer("a",lambda:None);assert h.pending()==("a",)
def test_remaining(db):
    with savepoint_hook_transaction(db,maximum=2) as (_,h):assert h.remaining()==2
def test_savepoint(db):
    seen=[]
    with savepoint_hook_transaction(db) as (_,h):
        h.defer_call("a",seen.append,1)
        with pytest.raises(ValueError):
            with h.savepoint():h.cancel("a");h.defer_call("b",seen.append,2);raise ValueError()
    assert seen==[1]
def test_cancel(db):
    with savepoint_hook_transaction(db) as (_,h):h.defer("a",lambda:None);assert h.cancel("a")
def test_discard(db):
    seen=[]
    with pytest.raises(ValueError):
        with savepoint_hook_transaction(db) as (_,h):h.defer_call("a",seen.append,1);raise ValueError()
    assert seen==[]
def test_execute(db):
    with db.transaction() as s:
        h=SavepointCommitHooks(s)
        with pytest.raises(RuntimeError):h.execute()
def test_transaction(db):
    seen=[]
    with savepoint_hook_transaction(db) as (_,h):
        with h.savepoint():h.defer_call("a",seen.append,1)
        assert seen==[]
    assert seen==[1]
def test_run(db):assert run_savepoint_hooks(db,lambda s,h:42)==42
