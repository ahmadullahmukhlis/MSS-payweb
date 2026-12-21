from pyweb.event_listener_registry import ListenerRegistry
import pytest

def first(value): return value+1
def second(value): return value+2

@pytest.fixture
def reg():
    r=ListenerRegistry();r.add('a',first,priority=10);r.add('a',second);r.add('b',first);return r

def test_total_count(reg):
    assert reg.total_count()==3

def test_has_event(reg):
    assert reg.has_event('a')

def test_listener_events(reg):
    assert reg.listener_events(first)==('a','b')

def test_listener_priority(reg):
    assert reg.listener_priority('a',first)==10

def test_catalog(reg):
    assert reg.catalog()=={'a':(10,0),'b':(0,)}

def test_remove_listener(reg):
    assert reg.remove_listener(first)==2 and reg.names()==('a',)

def test_forget_many(reg):
    assert reg.forget_many(['a','b'])=={'a':2,'b':1}

def test_add_many(reg):
    assert reg.add_many('c',[(first,0),(second,1)]).dispatch('c',1)==(3,2)

def test_dispatch_if(reg):
    assert reg.dispatch_if(False,'a',1)==() and reg.dispatch_if(True,'a',1)==(2,3)

def test_dispatch_many(reg):
    assert reg.dispatch_many([('a',1),('b',2)])==((2,3),(3,))

def test_batch_is_prevalidated(reg):
    with pytest.raises(ValueError): reg.add_many('a',[(lambda x:x,0),(first,0)])
    assert reg.count('a')==2
