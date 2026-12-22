from pyweb import event_listener_registry as m
import pytest
def f(v):return v
def g(v):return v+1
def registry():
    r=m.ListenerRegistry();r.add('a',f);return r

def test_snapshot():
    assert registry().snapshot()=={'a':((0,f),)}

def test_restore_snapshot():
    assert m.ListenerRegistry().restore_snapshot(registry().snapshot()).has('a',f)

def test_clone():
    assert registry().clone().has('a',f)

def test_merge_disjoint():
    assert registry().merge_disjoint(m.ListenerRegistry()).count('a')==1

def test_replace_event():
    assert registry().replace_event('a',[(g,1)]).has('a',g)

def test_add_events():
    assert registry().add_events({'b':[(g,2)]}).count('b')==1

def test_dispatch_isolated():
    assert registry().dispatch_isolated('a',1)[0]['result']==1

def test_require_events():
    assert registry().require_events(['a'])==('a',)

def test_dispatch_authorized():
    assert registry().dispatch_authorized('a',1,actor=1,authorize=lambda *v:True)==(1,)

def test_require_capacity():
    assert registry().require_capacity(2)==1
