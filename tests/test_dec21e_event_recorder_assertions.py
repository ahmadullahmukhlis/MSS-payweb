from pyweb.testing_event_recording_listener import EventRecorder

def test_count():
    from unittest.mock import Mock
    e=EventRecorder()
    fn=e.attach(Mock(),'ready')
    fn({'id':1})
    assert e.count('ready')==1

def test_remaining():
    from unittest.mock import Mock
    e=EventRecorder()
    fn=e.attach(Mock(),'ready')
    fn({'id':1})
    assert e.remaining()==e.limit-1

def test_first():
    from unittest.mock import Mock
    e=EventRecorder()
    fn=e.attach(Mock(),'ready')
    fn({'id':1})
    assert e.first('ready')=={'id':1}

def test_last():
    from unittest.mock import Mock
    e=EventRecorder()
    fn=e.attach(Mock(),'ready')
    fn({'id':1})
    assert e.last('ready')=={'id':1}

def test_assert_total():
    from unittest.mock import Mock
    e=EventRecorder()
    fn=e.attach(Mock(),'ready')
    fn({'id':1})
    assert e.assert_total(1) is None

def test_assert_empty():
    from unittest.mock import Mock
    e=EventRecorder()
    fn=e.attach(Mock(),'ready')
    fn({'id':1})
    assert e.drain() and e.assert_empty() is None

def test_assert_only():
    from unittest.mock import Mock
    e=EventRecorder()
    fn=e.attach(Mock(),'ready')
    fn({'id':1})
    assert e.assert_only('ready') is None

def test_assert_payload_sequence():
    from unittest.mock import Mock
    e=EventRecorder()
    fn=e.attach(Mock(),'ready')
    fn({'id':1})
    assert e.assert_payload_sequence('ready',[{'id':1}]) is None

def test_assert_all_payloads():
    from unittest.mock import Mock
    e=EventRecorder()
    fn=e.attach(Mock(),'ready')
    fn({'id':1})
    assert e.assert_all_payloads('ready',lambda p:p['id']==1) is None

def test_has_payload():
    from unittest.mock import Mock
    e=EventRecorder()
    fn=e.attach(Mock(),'ready')
    fn({'id':1})
    assert e.has_payload('ready',lambda p:p['id']==1)
