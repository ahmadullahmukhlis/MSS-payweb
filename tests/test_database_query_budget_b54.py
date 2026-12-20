import pytest
from sqlalchemy import create_engine,text
from pyweb.database_query_budget import query_budget
@pytest.fixture
def conn():
    e=create_engine('sqlite://')
    with e.connect() as c:yield c
    e.dispose()
def run(c):return c.scalar(text('select 1'))

def test_zero(conn):
    with query_budget(conn,0) as s:pass
    assert s=={'count':0}

def test_exact(conn):
    with query_budget(conn,1) as s:assert run(conn)==1
    assert s['count']==1

def test_overflow(conn):
    with pytest.raises(RuntimeError):
        with query_budget(conn,0) as s:run(conn)
    assert s['count']==1

def test_cleanup(conn):
    with pytest.raises(RuntimeError):
        with query_budget(conn,0):run(conn)
    assert run(conn)==1

def test_observe_only(conn):
    with query_budget(conn,0,enforce=False) as s:run(conn);run(conn)
    assert s['count']==2

def test_nested(conn):
    with query_budget(conn,3) as a:
        run(conn)
        with query_budget(conn,1) as b:run(conn)
        run(conn)
    assert a['count']==3 and b['count']==1

def test_mutation(conn):
    with query_budget(conn,1) as s:
        run(conn);s['count']=0
        with pytest.raises(RuntimeError):run(conn)

def test_boolean(conn):
    with pytest.raises(ValueError):
        with query_budget(conn,True):pass

def test_cap(conn):
    with pytest.raises(ValueError):
        with query_budget(conn,2**31):pass

def test_mode(conn):
    with pytest.raises(ValueError):
        with query_budget(conn,1,enforce=1):pass
