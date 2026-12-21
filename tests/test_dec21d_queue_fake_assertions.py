from pyweb.queue_test_dispatch_recorder import RecordingQueue

def test_assert_nothing_dispatched():
    q=RecordingQueue()
    q.register('a',lambda:None);q.register('b',lambda:None)
    q.dispatch('a',{'x':1});q.dispatch('b',2,delay=3)
    assert q.drain() and q.assert_nothing_dispatched() is None

def test_assert_total():
    q=RecordingQueue()
    q.register('a',lambda:None);q.register('b',lambda:None)
    q.dispatch('a',{'x':1});q.dispatch('b',2,delay=3)
    assert q.assert_total(2) is None

def test_names():
    q=RecordingQueue()
    q.register('a',lambda:None);q.register('b',lambda:None)
    q.dispatch('a',{'x':1});q.dispatch('b',2,delay=3)
    assert q.names()==('a','b')

def test_first():
    q=RecordingQueue()
    q.register('a',lambda:None);q.register('b',lambda:None)
    q.dispatch('a',{'x':1});q.dispatch('b',2,delay=3)
    assert q.first('a')[1]=={'x':1}

def test_last():
    q=RecordingQueue()
    q.register('a',lambda:None);q.register('b',lambda:None)
    q.dispatch('a',{'x':1});q.dispatch('b',2,delay=3)
    assert q.last('b')[2]==3

def test_assert_only():
    q=RecordingQueue()
    q.register('a',lambda:None);q.register('b',lambda:None)
    q.dispatch('a',{'x':1});q.dispatch('b',2,delay=3)
    assert q.assert_only('a','b') is None

def test_assert_payload_sequence():
    q=RecordingQueue()
    q.register('a',lambda:None);q.register('b',lambda:None)
    q.dispatch('a',{'x':1});q.dispatch('b',2,delay=3)
    assert q.assert_payload_sequence('a',[{'x':1}]) is None

def test_assert_no_delay():
    q=RecordingQueue()
    q.register('a',lambda:None);q.register('b',lambda:None)
    q.dispatch('a',{'x':1});q.dispatch('b',2,delay=3)
    assert q.assert_no_delay('a') is None

def test_checkpoint():
    q=RecordingQueue()
    q.register('a',lambda:None);q.register('b',lambda:None)
    q.dispatch('a',{'x':1});q.dispatch('b',2,delay=3)
    assert q.checkpoint()==2

def test_since():
    q=RecordingQueue()
    q.register('a',lambda:None);q.register('b',lambda:None)
    q.dispatch('a',{'x':1});q.dispatch('b',2,delay=3)
    assert q.since(1)==(('b',2,3),)
