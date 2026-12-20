import pytest
from pyweb.queue_job_dispatch_contract import dispatch_checked
class Queue:
    handlers={'mail':object()}
    def __init__(self): self.calls=[]
    def dispatch(self,*args,**kw): self.calls.append((args,kw));return 1

def test_dispatch():
    q=Queue();assert dispatch_checked(q,'mail',{'id':1})==1

def test_nested():
    q=Queue();dispatch_checked(q,'mail',{'a':[None,True,2]})
    assert q.calls[0][0][1]=={'a':[None,True,2]}

def test_session_forwarded():
    q=Queue();s=object();dispatch_checked(q,'mail',None,session=s)
    assert q.calls[0][1]['session'] is s

def test_unknown_handler():
    with pytest.raises(ValueError): dispatch_checked(Queue(),'missing',{})

def test_nonstring_key():
    with pytest.raises(ValueError): dispatch_checked(Queue(),'mail',{1:'a','1':'b'})

def test_nested_nonstring_key():
    with pytest.raises(ValueError): dispatch_checked(Queue(),'mail',[{1:'a'}])

def test_nonfinite():
    with pytest.raises(ValueError): dispatch_checked(Queue(),'mail',float('nan'))

def test_cycle():
    p=[];p.append(p)
    with pytest.raises(ValueError): dispatch_checked(Queue(),'mail',p)

def test_unsupported():
    with pytest.raises(ValueError): dispatch_checked(Queue(),'mail',object())

def test_budget_no_dispatch():
    q=Queue()
    with pytest.raises(ValueError): dispatch_checked(q,'mail',{'a':'long'},max_bytes=2)
    assert not q.calls
