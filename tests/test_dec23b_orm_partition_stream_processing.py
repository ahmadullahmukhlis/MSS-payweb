from pyweb.orm_query_chunk_stream import *
import pytest
from sqlalchemy import create_engine,select,literal,union_all
from sqlalchemy.orm import Session
@pytest.fixture
def sample():
    engine=create_engine("sqlite://")
    with Session(engine) as session:
        yield session,union_all(select(literal(1).label("n")),select(literal(2).label("n")),select(literal(3).label("n")))
    engine.dispose()

def test_stream_values(sample):
    assert list(stream_values(*sample,size=2))==[1,2,3]

def test_stream_mappings(sample):
    assert list(stream_mappings(*sample))==[{"n":1},{"n":2},{"n":3}]

def test_stream_take(sample):
    assert stream_take(*sample,2)==(1,2)

def test_stream_reduce(sample):
    assert stream_reduce(*sample,lambda a,b:a+b,0)==6

def test_stream_map(sample):
    assert list(stream_map(*sample,lambda x:x*2))==[2,4,6]

def test_stream_filter(sample):
    assert list(stream_filter(*sample,lambda x:x>1))==[2,3]

def test_stream_any(sample):
    assert stream_any(*sample,lambda x:x==2)

def test_stream_all(sample):
    assert stream_all(*sample,lambda x:x>0)

def test_stream_count(sample):
    assert stream_count(*sample)==3

def test_stream_bounded_collect(sample):
    assert stream_bounded_collect(*sample,maximum=3)==(1,2,3)
