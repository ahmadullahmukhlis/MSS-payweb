import pytest
from types import SimpleNamespace
from pyweb.orm_query_streaming import stream
def setup():
    class Result:
        closed=False
        def __iter__(self):return iter([1,2,3])
        def close(self):self.closed=True
    result=Result();seen=[]
    stmt=SimpleNamespace(execution_options=lambda **kw:seen.append(kw) or 'stmt')
    return SimpleNamespace(_select=lambda:stmt,session=SimpleNamespace(scalars=lambda _:result)),result,seen

def test_contract_1():
    q,r,_=setup();assert list(stream(q))==[1,2,3] and r.closed

def test_contract_2():
    q,r,_=setup();assert list(stream(q,max_rows=1))==[1] and r.closed

def test_contract_3():
    q,r,_=setup();assert list(stream(q,max_rows=3))==[1,2,3] and r.closed

def test_contract_4():
    q,r,_=setup();assert list(stream(q,cancelled=lambda:True))==[] and not r.closed

def test_contract_5():
    q,r,_=setup();flags=iter([False,False,True]);assert list(stream(q,cancelled=lambda:next(flags)))==[1] and r.closed

def test_contract_6():
    q,r,_=setup();g=stream(q);assert next(g)==1;g.close();assert r.closed

def test_contract_7():
    q,r,s=setup();list(stream(q,batch_size=2));assert s==[{'yield_per':2}]

def test_contract_8():
    with pytest.raises(ValueError):list(stream(None,batch_size=True))

def test_contract_9():
    with pytest.raises(ValueError):list(stream(None,max_rows=0))

def test_contract_10():
    with pytest.raises(ValueError):list(stream(None,cancelled=1))
