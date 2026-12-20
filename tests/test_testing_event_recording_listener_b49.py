import pytest
from pyweb.services import Events
from pyweb.testing_event_recording_listener import EventRecorder
def setup(**kw):
    b=Events();r=EventRecorder(**kw);r.attach(b,'a');r.attach(b,'b');return b,r

def test_capture():
    b,r=setup();b.dispatch('a',1);assert r.snapshot()==(('a',1),)

def test_defensive_snapshot():
    b,r=setup();b.dispatch('a',{'x':1});r.snapshot()[0][1]['x']=2;assert r.assert_emitted('a')==[{'x':1}]

def test_input_copy():
    b,r=setup();p={'x':1};b.dispatch('a',p);p['x']=2;assert r.assert_emitted('a')==[{'x':1}]

def test_order():
    b,r=setup();b.dispatch('b',1);b.dispatch('a',2);r.assert_order(['b','a'])

def test_wrong_order():
    b,r=setup();b.dispatch('a',1)
    with pytest.raises(AssertionError):r.assert_order(['b'])

def test_reset():
    b,r=setup();b.dispatch('a',1);r.reset();r.assert_order([])

def test_limit():
    b,r=setup(limit=1);b.dispatch('a',1)
    with pytest.raises(RuntimeError):b.dispatch('b',2)

def test_zero_count():
    _,r=setup();assert r.assert_emitted('a',count=0)==[]

def test_invalid_count():
    _,r=setup()
    with pytest.raises(ValueError):r.assert_emitted('a',count=True)

def test_invalid_sequence():
    _,r=setup()
    with pytest.raises(ValueError):r.assert_order('a')
