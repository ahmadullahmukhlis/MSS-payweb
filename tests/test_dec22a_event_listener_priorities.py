import pytest
from pyweb.event_listener_priorities import *
E=[("a",lambda p:p,0,False)]
def test_entries():
    with pytest.raises(ValueError):listener_scope_entries(E*2,maximum=1)
def test_register():assert len(listener_scope_register(PriorityEvents(),E))==1
def test_remove():
    e=PriorityEvents();tokens=listener_scope_register(e,E);assert listener_scope_remove(e,tokens)==tokens
def test_scope():
    e=PriorityEvents()
    with pytest.raises(ValueError):
        with listener_scope(e,E):raise ValueError()
    assert e.count()==0
def test_when():assert listener_when(lambda _:False,lambda _:1)(None) is None
def test_transform():assert listener_transform(lambda v:v+1,lambda v:v*2)(2)==6
def test_auth():
    with pytest.raises(PermissionError):listener_authorized(lambda *_:False,str,1)(1)
def test_observe():
    seen=[];assert listener_observed(str,seen.append)(1)=="1" and seen==["start","completed"]
def test_dispatch():
    e=PriorityEvents();assert listener_scope_dispatch(e,E,"a",1)["results"][0][1]==1 and e.count()==0
def test_settled():
    with pytest.raises(RuntimeError):listener_require_settled({"errors":{1:"ValueError"},"results":()})
