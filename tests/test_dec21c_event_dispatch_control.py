from pyweb.services import Events

def test_listen_if_missing():
    events=Events()
    listener=lambda v:v+1
    events.listen('test',listener)
    assert not events.listen_if_missing('test',listener)

def test_listeners():
    events=Events()
    listener=lambda v:v+1
    events.listen('test',listener)
    assert events.listeners('test')==(listener,)

def test_listener_catalog():
    events=Events()
    listener=lambda v:v+1
    events.listen('test',listener)
    assert events.listener_catalog()=={'test':1}

def test_total_listener_count():
    events=Events()
    listener=lambda v:v+1
    events.listen('test',listener)
    assert events.total_listener_count()==1

def test_forget_many():
    events=Events()
    listener=lambda v:v+1
    events.listen('test',listener)
    assert events.forget_many(['test','other'])==1

def test_clear():
    events=Events()
    listener=lambda v:v+1
    events.listen('test',listener)
    assert events.clear()==1 and not events.event_names()

def test_dispatch_if():
    events=Events()
    listener=lambda v:v+1
    events.listen('test',listener)
    assert events.dispatch_if(True,'test',2)==[3]

def test_dispatch_many():
    events=Events()
    listener=lambda v:v+1
    events.listen('test',listener)
    assert events.dispatch_many([('test',1),('test',2)])==[[2],[3]]

def test_dispatch_settled():
    events=Events()
    listener=lambda v:v+1
    events.listen('test',listener)
    assert events.dispatch_settled('test',1)=={'results':[(0,2)],'errors':{}}

def test_dispatch_while():
    events=Events()
    listener=lambda v:v+1
    events.listen('test',listener)
    assert events.dispatch_while('test',2,predicate=lambda v:v<3)==[3]
