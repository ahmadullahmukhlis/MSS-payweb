from pyweb.orm_query_streaming import *
import pytest
from types import SimpleNamespace
class Result:
    def __init__(self): self.closed=False
    def __iter__(self): return iter([1,2,3])
    def close(self): self.closed=True
class Query:
    def __init__(self):
        self.result=Result()
        self.session=SimpleNamespace(scalars=lambda s:self.result)
    def _select(self): return SimpleNamespace(execution_options=lambda **kw:None)

def test_stream_batches():
    assert list(stream_batches(Query(),batch_size=2))==[(1,2),(3,)]

def test_stream_map():
    assert list(stream_map(Query(),lambda x:x*2))==[2,4,6]

def test_stream_filter():
    assert list(stream_filter(Query(),lambda x:x>1))==[2,3]

def test_stream_reduce():
    assert stream_reduce(Query(),lambda a,b:a+b,0)==6

def test_stream_take_while():
    assert list(stream_take_while(Query(),lambda x:x<3))==[1,2]

def test_stream_first_match():
    assert stream_first_match(Query(),lambda x:x==2)==2

def test_stream_every():
    assert stream_every(Query(),lambda x:x>0)

def test_stream_count():
    assert stream_count(Query())==3

def test_stream_process_batches():
    assert stream_process_batches(Query(),lambda b:None,batch_size=2)==3

def test_stream_authorized():
    assert list(stream_authorized(Query(),actor="u",authorize=lambda *a:True))==[1,2,3]
