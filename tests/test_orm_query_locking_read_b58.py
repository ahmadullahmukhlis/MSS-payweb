import pytest
from types import SimpleNamespace
from sqlalchemy import select,Column,Integer,Table,MetaData
from sqlalchemy.dialects import postgresql
from pyweb.orm_query_locking_read import lock_rows
T=Table('items',MetaData(),Column('id',Integer,primary_key=True))
def run(*,dialect='postgresql',active=True,limit=None,**kw):
    seen=[]
    closed=[]
    class S:
        def in_transaction(self):return active
        def get_bind(self):return SimpleNamespace(dialect=SimpleNamespace(name=dialect))
        def scalars(self,stmt):
            seen.append(str(stmt.compile(dialect=postgresql.dialect(),compile_kwargs={'literal_binds':True})))
            return SimpleNamespace(unique=lambda: iter([1]), close=lambda: closed.append(True))
    q=SimpleNamespace(session=S(),model=T,_select=lambda:select(T).limit(limit))
    assert lock_rows(q,**kw)==[1]
    assert closed == [True]
    return seen[0]

def test_contract_1():
    assert 'FOR UPDATE' in run()

def test_contract_2():
    assert 'FOR SHARE' in run(shared=True)

def test_contract_3():
    assert 'NOWAIT' in run(nowait=True)

def test_contract_4():
    assert 'SKIP LOCKED' in run(skip_locked=True)

def test_contract_5():
    assert 'LIMIT 2' in run(max_rows=2)

def test_contract_6():
    assert 'LIMIT 1' in run(limit=1,max_rows=2)

def test_contract_7():
    with pytest.raises(ValueError):run(nowait=True,skip_locked=True)

def test_contract_8():
    with pytest.raises(ValueError):run(max_rows=True)

def test_contract_9():
    with pytest.raises(RuntimeError):run(active=False)

def test_contract_10():
    with pytest.raises(NotImplementedError):run(dialect='sqlite')
