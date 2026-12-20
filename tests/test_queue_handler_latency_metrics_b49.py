import pytest
from pyweb.queue_handler_latency_metrics import instrument
def run(handler,clock=lambda:1,*args,**kw):
    rows=[];wrapped=instrument(handler,rows.append,name='job',clock=clock)
    return wrapped(*args,**kw),rows

def test_success():
    value,rows=run(lambda p:p,lambda:1,7);assert value==7 and rows==[{'handler':'job','outcome':'completed','seconds':0}]

def test_elapsed():
    times=iter([1,3]);assert run(lambda p:p,lambda:next(times),1)[1][0]['seconds']==2

def test_negative_clock():
    times=iter([3,1]);assert run(lambda p:p,lambda:next(times),1)[1][0]['seconds']==0

def test_context():
    assert run(lambda p,c:p+c,lambda:1,2,3)[0]==5

def test_kwargs():
    assert run(lambda p,*,factor:p*factor,lambda:1,2,factor=3)[0]==6

def test_handler_failure():
    rows=[]
    def fail(p):raise KeyError('job')
    with pytest.raises(KeyError):instrument(fail,rows.append,name='job',clock=lambda:1)(0)
    assert rows[0]['outcome']=='failed'

def test_broken_recorder():
    def fail(row):raise RuntimeError('metrics')
    assert instrument(lambda p:p,fail,name='job')(3)==3

def test_broken_clock():
    def fail():raise RuntimeError('clock')
    assert run(lambda p:p,fail,3)==(3,[])

def test_nonfinite():
    assert run(lambda p:p,lambda:float('nan'),1)==(1,[])

def test_bad_name():
    with pytest.raises(ValueError):instrument(lambda p:p,lambda r:None,name=' ')
