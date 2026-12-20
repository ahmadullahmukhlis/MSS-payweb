import pytest
from pyweb.scheduler_task_registration_contract import TaskRegistry
class S:
    def __init__(self):self.calls=[]
    def every(self,*a):self.calls.append(a)
def setup(**kw):return TaskRegistry(S(),**kw)

def test_register():
    r=setup();r.every('a',10,lambda:None);assert r.inventory()=={'a':10}

def test_forward():
    r=setup();f=lambda:None;r.every('a',10,f);assert r.scheduler.calls==[(10,f)]

def test_duplicate():
    r=setup();r.every('a',1,lambda:None)
    with pytest.raises(ValueError):r.every('a',2,lambda:None)

def test_capacity():
    r=setup(max_tasks=1);r.every('a',1,lambda:None)
    with pytest.raises(ValueError):r.every('b',1,lambda:None)

def test_missing():
    assert setup().missing('b','a','a')==['a','b']

def test_require():
    with pytest.raises(RuntimeError):setup().require('a')

def test_ready():
    r=setup();r.every('a',1,lambda:None);assert r.require('a') is None

def test_snapshot():
    r=setup();r.every('a',1,lambda:None);r.inventory().clear();assert r.inventory()=={'a':1}

def test_invalid_interval():
    with pytest.raises(ValueError):setup().every('a',True,lambda:None)

def test_invalid_capacity():
    with pytest.raises(ValueError):setup(max_tasks=0)
