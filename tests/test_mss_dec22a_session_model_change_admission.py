from pyweb import database_session_cleanliness_contract as m
import pytest
class A: pass
class B: pass
class S:
    new=[A()]
    dirty=[B()]
    deleted=[]
    def is_modified(self,row,**kw): return True

def test_pending_model_inventory():
    assert m.pending_model_inventory(S(),[A,B])[A]['new']==1

def test_pending_model_budget():
    assert m.pending_model_budget(S(),{A:{'new':1}})[A]['new']==1

def test_require_model_write_policy():
    assert m.require_model_write_policy(S(),{A:{'new':1},B:{'dirty':1}})[B]['dirty']==1

def test_pending_model_overruns():
    assert m.pending_model_overruns(S(),{A:{'new':0}})[A]['new']==1

def test_pending_unapproved_models():
    assert m.pending_unapproved_models(S(),[A])==(B,)

def test_pending_model_policy_report():
    assert not m.pending_model_policy_report(S(),{A:{'new':1}})['allowed']

def test_flush_model_policy():
    assert _flush()[A]['new']==1

def test_model_policy_savepoint():
    assert hasattr(m.model_policy_savepoint(S(),{A:{}}),'__enter__')

def test_model_policy_transaction():
    assert _transaction()==7

def test_pending_model_require_empty():
    assert m.pending_model_require_empty(S(),str).__class__ is S

def _flush():
    class T(S):
        def flush(self): self.new=[];self.dirty=[]
    return m.flush_model_policy(T(),{A:{'new':1},B:{'dirty':1}})
def _transaction():
    from contextlib import contextmanager
    class T(S):
        def flush(self): self.new=[];self.dirty=[]
    class DB:
        @contextmanager
        def transaction(self): yield T()
    return m.model_policy_transaction(DB(),lambda s:7,{A:{'new':1},B:{'dirty':1}})
def test_unapproved():
    with pytest.raises(RuntimeError): m.require_model_write_policy(S(),{A:{'new':1}})
