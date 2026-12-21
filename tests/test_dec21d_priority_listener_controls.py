from pyweb.event_listener_registry import ListenerRegistry

def test_names():
    r=ListenerRegistry()
    a=lambda x:x+1
    b=lambda x:x*2
    r.add('test',a,priority=1);r.add('test',b,priority=2)
    assert r.names()==('test',)

def test_count():
    r=ListenerRegistry()
    a=lambda x:x+1
    b=lambda x:x*2
    r.add('test',a,priority=1);r.add('test',b,priority=2)
    assert r.count('test')==2

def test_has():
    r=ListenerRegistry()
    a=lambda x:x+1
    b=lambda x:x*2
    r.add('test',a,priority=1);r.add('test',b,priority=2)
    assert r.has('test',a)

def test_priorities():
    r=ListenerRegistry()
    a=lambda x:x+1
    b=lambda x:x*2
    r.add('test',a,priority=1);r.add('test',b,priority=2)
    assert r.priorities('test')==(2,1)

def test_reprioritize():
    r=ListenerRegistry()
    a=lambda x:x+1
    b=lambda x:x*2
    r.add('test',a,priority=1);r.add('test',b,priority=2)
    assert r.reprioritize('test',a,3) and r.listeners('test')[0] is a

def test_forget():
    r=ListenerRegistry()
    a=lambda x:x+1
    b=lambda x:x*2
    r.add('test',a,priority=1);r.add('test',b,priority=2)
    assert r.forget('test')==2

def test_clear():
    r=ListenerRegistry()
    a=lambda x:x+1
    b=lambda x:x*2
    r.add('test',a,priority=1);r.add('test',b,priority=2)
    assert r.clear()==2

def test_dispatch_until():
    r=ListenerRegistry()
    a=lambda x:x+1
    b=lambda x:x*2
    r.add('test',a,priority=1);r.add('test',b,priority=2)
    assert r.dispatch_until('test',3)==6

def test_dispatch_settled():
    r=ListenerRegistry()
    a=lambda x:x+1
    b=lambda x:x*2
    r.add('test',a,priority=1);r.add('test',b,priority=2)
    assert r.dispatch_settled('test',3)['results']==((0,6),(1,4))

def test_add_if_missing():
    r=ListenerRegistry()
    a=lambda x:x+1
    b=lambda x:x*2
    r.add('test',a,priority=1);r.add('test',b,priority=2)
    assert not r.add_if_missing('test',a)
