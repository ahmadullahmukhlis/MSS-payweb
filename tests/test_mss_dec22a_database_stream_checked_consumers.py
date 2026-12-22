from pyweb import database_query_stream_budget as m
import pytest
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
@pytest.fixture
def session():
    engine=create_engine('sqlite://')
    try:
        with Session(engine) as s: yield s
    finally: engine.dispose()
stmt=text('select 1 as n union all select 2 as n')

def test_stream_checked_map(session):
    assert tuple(m.stream_checked_map(session,stmt,lambda r:r[0]*2))==(2,4)

def test_stream_checked_filter(session):
    assert tuple(r[0] for r in m.stream_checked_filter(session,stmt,lambda r:r[0]==2))==(2,)

def test_stream_checked_reduce(session):
    assert m.stream_checked_reduce(session,stmt,lambda a,r:a+r[0],0)==3

def test_stream_bounded_json(session):
    assert b''.join(m.stream_bounded_json(session,stmt))==b'{"n":1}\n{"n":2}\n'

def test_stream_json_manifest(session):
    assert m.stream_json_manifest(session,stmt)['rows']==2

def test_stream_require_count(session):
    assert m.stream_require_count(session,stmt,2)==2

def test_stream_require_all(session):
    assert m.stream_require_all(session,stmt,lambda r:r[0]>0)

def test_stream_partition_consume(session):
    assert m.stream_partition_consume(session,stmt,lambda b:None,batch_size=1)==2

def test_stream_scalar_distinct(session):
    assert m.stream_scalar_distinct(session,stmt)==(1,2)

def test_stream_scalar_histogram(session):
    assert m.stream_scalar_histogram(session,stmt)=={1:1,2:1}

def test_byte_budget(session):
    with pytest.raises(ValueError): list(m.stream_bounded_json(session,stmt,max_bytes=1))
