import pytest
from contextlib import contextmanager
from types import SimpleNamespace as N
from sqlalchemy.exc import OperationalError
from pyweb import database_transaction_retry_classification as m

def error(code,number=1213):
    exc=Exception(number,"private");exc.sqlstate=code
    return OperationalError("private",{},exc)
class DB:
    def __init__(self,dialect="postgresql"):
        self.engine=N(dialect=N(name=dialect));self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1;yield self.calls

def test_connection_sqlstate_overrides_mysql_error_number():
    assert m.transaction_retry_reason(error("08006"),mysql=True) is None

def test_explicit_lock_retry_and_budget():
    failure=error("55P03",0)
    assert not m.retry_budget_decision(failure,"postgresql",attempt=1,max_attempts=2,spent=0,maximum_wait=1)["retry"]
    assert m.retry_budget_decision(failure,"postgresql",attempt=1,max_attempts=2,spent=0,maximum_wait=1,retry_lock_unavailable=True)["retry"]
    assert not m.retry_budget_decision(failure,"postgresql",attempt=1,max_attempts=2,spent=0,maximum_wait=0,retry_lock_unavailable=True)["retry"]

def test_legacy_runner_honors_lock_policy():
    db=DB();wait=[]
    def operation(session):
        if session==1:raise error("55P03",0)
        return 42
    assert m.run_retry_transaction(db,operation,retry_lock_unavailable=True,sleep=wait.append)==42
    assert wait==[.05] and db.calls==2

def test_async_callbacks_and_unknown_dialect_preflight():
    async def invalid(*a):pass
    db=DB()
    with pytest.raises(TypeError):m.run_policy_transaction(db,invalid,m.retry_policy_document())
    with pytest.raises(TypeError):m.run_retry_transaction(db,lambda _:1,sleep=invalid)
    other=DB("unsupported")
    with pytest.raises(ValueError):m.run_policy_transaction(other,lambda _:1,m.retry_policy_document())
    assert db.calls==other.calls==0

def test_invalid_policy_even_without_retry():
    with pytest.raises(ValueError):m.retry_decision_for_dialect(ValueError(),"sqlite",attempt=1,max_attempts=1,retry_lock_unavailable=1)
    with pytest.raises(ValueError):m.retry_budget_decision(ValueError(),"sqlite",attempt=1,max_attempts=1,spent=0,maximum_wait=1,base=-1)
