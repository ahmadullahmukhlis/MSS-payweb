import pytest
from pyweb.database_query_stream_budget import stream_partitions
class Statement:
    def execution_options(self,**kw):
        self.options=kw
        return self
class Result:
    def __init__(self,rows):self.rows=rows;self.closed=False
    def __iter__(self):return iter(self.rows)
    def close(self):self.closed=True
class Session:
    def __init__(self,rows):self.result=Result(rows);self.calls=0
    def execute(self,statement):self.calls+=1;return self.result
def test_partitions():
    s=Session(range(5))
    assert list(stream_partitions(s,Statement(),batch_size=2))==[(0,1),(2,3),(4,)]
def test_empty():assert list(stream_partitions(Session([]),Statement()))==[]
def test_options():
    st=Statement()
    list(stream_partitions(Session([1]),st,batch_size=3))
    assert st.options=={"yield_per":3}
def test_exact_limit():assert list(stream_partitions(Session([1,2]),Statement(),max_rows=2))==[(1,2)]
def test_limit():
    s=Session(range(3))
    with pytest.raises(ValueError):list(stream_partitions(s,Statement(),max_rows=2))
    assert s.result.closed
def test_early_close():
    s=Session(range(4))
    g=stream_partitions(s,Statement(),batch_size=1)
    assert next(g)==(0,)
    g.close()
    assert s.result.closed
def test_cancel_before_query():
    s=Session([1])
    assert list(stream_partitions(s,Statement(),cancelled=lambda:True))==[] and s.calls==0
def test_cancel_midstream():
    s=Session(range(5)); flags=iter([False,False,True])
    assert list(stream_partitions(s,Statement(),cancelled=lambda:next(flags)))==[(0,)] and s.result.closed
def test_invalid_cancel():
    with pytest.raises(TypeError):list(stream_partitions(Session([]),Statement(),cancelled=lambda:1))
def test_invalid_batch():
    with pytest.raises(ValueError):list(stream_partitions(Session([]),Statement(),batch_size=True))
