import pytest
from pyweb.scheduler_callback_latency_observer import observed_callback
def broken(*a):raise RuntimeError('observer')
def run(fn,clock=lambda:1,*args,**kw):
    rows=[];result=observed_callback(fn,rows.append,name='job',clock=clock)(*args,**kw)
    return result,rows

def test_result():
    assert run(lambda:3)[0]==3

def test_duration():
    t=iter([2,5]);assert run(lambda:None,lambda:next(t))[1]==[{'name':'job','status':'completed','duration_seconds':3}]

def test_negative():
    t=iter([5,2]);assert run(lambda:None,lambda:next(t))[1][0]['duration_seconds']==0

def test_args():
    assert run(lambda a,b:a+b,lambda:1,2,3)[0]==5

def test_kwargs():
    assert run(lambda *,x:x,lambda:1,x=4)[0]==4

def test_clock_failure():
    assert run(lambda:7,broken)==(7,[])

def test_invalid_clock():
    assert run(lambda:7,lambda:float('nan'))==(7,[])

def test_recorder_failure():
    assert observed_callback(lambda:7,broken,name='job')()==7

def test_callback_error():
    rows=[]
    def fail():raise KeyError('job')
    with pytest.raises(KeyError):observed_callback(fail,rows.append,name='job',clock=lambda:1)()
    assert rows[0]['status']=='failed'

def test_invalid_name():
    with pytest.raises(ValueError):observed_callback(lambda:None,lambda x:None,name=' ')
