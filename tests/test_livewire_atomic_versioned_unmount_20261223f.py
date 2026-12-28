import pytest
from unittest.mock import Mock
from pyweb import livewire_release as m
def entry(identity='a'*32,version=1):return {'name':'Cart','identity':identity,'version':version}
def service():
    obj=Mock();obj._owner.return_value='owner';return obj

def test_release_entry():
    assert m.release_entry(**entry())==entry()

def test_release_plan():
    with pytest.raises(ValueError):m.release_plan([entry(),entry()])

def test_release_plan_digest():
    assert len(m.release_plan_digest([entry()]))==64

def test_authorize_release_plan():
    s=service();assert m.authorize_release_plan(s,1,[entry()])[0]=='owner'

def test_release_match():
    assert len(m.release_match('owner',entry(),0))==5

def test_release_batch():
    s=service();s.db.transaction.return_value.__enter__=Mock(return_value=Mock(execute=Mock(return_value=Mock(rowcount=1))));s.db.transaction.return_value.__exit__=Mock(return_value=False);assert m.release_batch(s,1,[entry()])=={'released':1}

def test_release_confirmed_batch():
    with pytest.raises(ValueError):m.release_confirmed_batch(service(),1,[entry()],expected='bad')

def test_release_inventory():
    with pytest.raises(m.HTTPException):m.release_inventory(service(),None,[entry()])

def test_release_require_ready():
    with pytest.raises(m.HTTPException):m.release_require_ready(service(),None,[entry()])

def test_release_batch_router():
    router=m.release_batch_router(service(),lambda:1)
    assert [(route.path,route.methods) for route in router.routes]==[
        ("/live-components/unmount-batch/preview",{"POST"}),
        ("/live-components/unmount-batch",{"POST"}),
    ]
