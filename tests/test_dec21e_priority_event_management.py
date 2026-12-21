from pyweb.event_listener_priorities import PriorityEvents

def test_has_token():
    e=PriorityEvents();a=e.listen('a',lambda p:p+1,priority=2);b=e.listen('a',lambda p:p*2,once=True)
    assert e.has_token(a)

def test_count():
    e=PriorityEvents();a=e.listen('a',lambda p:p+1,priority=2);b=e.listen('a',lambda p:p*2,once=True)
    assert e.count('a')==2

def test_names():
    e=PriorityEvents();a=e.listen('a',lambda p:p+1,priority=2);b=e.listen('a',lambda p:p*2,once=True)
    assert e.names()==('a',)

def test_reprioritize():
    e=PriorityEvents();a=e.listen('a',lambda p:p+1,priority=2);b=e.listen('a',lambda p:p*2,once=True)
    assert e.reprioritize(b,3) and e.dispatch('a',3)==[6,4]

def test_set_once():
    e=PriorityEvents();a=e.listen('a',lambda p:p+1,priority=2);b=e.listen('a',lambda p:p*2,once=True)
    assert e.set_once(a) and e.dispatch('a',2)==[3,4] and e.count()==0

def test_forget_event():
    e=PriorityEvents();a=e.listen('a',lambda p:p+1,priority=2);b=e.listen('a',lambda p:p*2,once=True)
    assert e.forget_event('a')==2

def test_clear():
    e=PriorityEvents();a=e.listen('a',lambda p:p+1,priority=2);b=e.listen('a',lambda p:p*2,once=True)
    assert e.clear()==2 and not e.has_token(a)

def test_remaining_capacity():
    e=PriorityEvents();a=e.listen('a',lambda p:p+1,priority=2);b=e.listen('a',lambda p:p*2,once=True)
    assert e.remaining_capacity()==9998

def test_dispatch_settled():
    e=PriorityEvents();a=e.listen('a',lambda p:p+1,priority=2);b=e.listen('a',lambda p:p*2,once=True)
    assert e.dispatch_settled('a',3)['results']==((a,4),(b,6))

def test_dispatch_until():
    e=PriorityEvents();a=e.listen('a',lambda p:p+1,priority=2);b=e.listen('a',lambda p:p*2,once=True)
    assert e.dispatch_until('a',3)==4 and e.has_token(b)
