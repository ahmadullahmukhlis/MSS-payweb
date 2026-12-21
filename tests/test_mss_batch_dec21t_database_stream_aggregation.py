from pyweb import database_query_stream_budget as m
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
import pytest
stmt=text('SELECT 1 AS value UNION ALL SELECT 2 UNION ALL SELECT 3')
@pytest.fixture
def s():
    e=create_engine('sqlite://')
    with Session(e) as session: yield session
    e.dispose()

def test_stream_exists(s):
    assert m.stream_exists(s,stmt)

def test_stream_last(s):
    assert m.stream_last(s,stmt)[0]==3

def test_stream_take(s):
    assert [r[0] for r in m.stream_take(s,stmt,2)]==[1,2]

def test_stream_any(s):
    assert m.stream_any(s,stmt,lambda r:r[0]==2)

def test_stream_all(s):
    assert m.stream_all(s,stmt,lambda r:r[0]>0)

def test_stream_count_matching(s):
    assert m.stream_count_matching(s,stmt,lambda r:r[0]>1)==2

def test_stream_scalar_sum(s):
    assert m.stream_scalar_sum(s,stmt)==6

def test_stream_scalar_average(s):
    assert m.stream_scalar_average(s,stmt)==2

def test_stream_scalar_bounds(s):
    assert m.stream_scalar_bounds(s,stmt)==(1,3)

def test_stream_scalar_report(s):
    assert m.stream_scalar_report(s,stmt)=={'count':3,'nulls':0}

def test_row_budget(s):
    with pytest.raises(ValueError): m.stream_scalar_sum(s,stmt,max_rows=1)
