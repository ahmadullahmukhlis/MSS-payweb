import pytest
from sqlalchemy import select,literal,union_all
from pyweb.database import Database
from pyweb.database_query_stream_budget import stream_rows
class Result:
    def __init__(self):self.closed=False
    def __iter__(self):return iter([1,2,3])
    def close(self):self.closed=True
class Session:
    def __init__(self):self.result=Result();self.calls=0
    def execute(self,stmt):self.calls+=1;return self.result
STMT=select(literal(1))

def test_rows():
    s=Session();assert list(stream_rows(s,STMT))==[1,2,3]

def test_exact_limit():
    assert list(stream_rows(Session(),STMT,max_rows=3))==[1,2,3]

def test_exceed_close():
    s=Session()
    with pytest.raises(ValueError):list(stream_rows(s,STMT,max_rows=2))
    assert s.result.closed

def test_initial_cancel():
    s=Session();assert list(stream_rows(s,STMT,cancelled=lambda:True))==[] and s.calls==0

def test_mid_cancel():
    s=Session();checks=iter([False,False,True]);assert list(stream_rows(s,STMT,cancelled=lambda:next(checks)))==[1] and s.result.closed

def test_close_generator():
    s=Session();g=stream_rows(s,STMT);next(g);g.close();assert s.result.closed

def test_bad_callback():
    with pytest.raises(TypeError):list(stream_rows(Session(),STMT,cancelled=lambda:1))

def test_invalid_batch():
    with pytest.raises(ValueError):list(stream_rows(Session(),STMT,batch_size=0))

def test_invalid_cap():
    with pytest.raises(ValueError):list(stream_rows(Session(),STMT,max_rows=True))

def test_sqlite():
    d=Database('sqlite://')
    try:
        with d.transaction() as s:assert [r[0] for r in stream_rows(s,union_all(STMT,select(literal(2))))]==[1,2]
    finally:d.engine.dispose()
