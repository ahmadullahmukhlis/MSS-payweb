import pytest
from pyweb.database import Database
from pyweb.distributed import Broadcast,BroadcastBus
from pyweb.broadcast_bounded_channel_retention import prune_channel
@pytest.fixture
def bus():
    d=Database('sqlite://');Broadcast.__table__.create(d.engine)
    with d.transaction() as s:
        for channel,stamp in [('a',1),('a',2),('b',1),('a',10)]:s.add(Broadcast(channel=channel,created=stamp,payload='null'))
    yield BroadcastBus(d)
    d.engine.dispose()

def test_dry_run(bus):
    assert prune_channel(bus,'a',before=10)=={'selected':2,'deleted':0}

def test_confirmed(bus):
    assert prune_channel(bus,'a',before=10,confirmed=True)=={'selected':2,'deleted':2}

def test_channel_scope(bus):
    prune_channel(bus,'a',before=10,confirmed=True);assert len(bus.poll('b'))==1

def test_boundary(bus):
    prune_channel(bus,'a',before=10,confirmed=True);assert len(bus.poll('a'))==1

def test_limit(bus):
    assert prune_channel(bus,'a',before=10,limit=1)['selected']==1

def test_cursor(bus):
    assert prune_channel(bus,'a',before=10,after=1)['selected']==1

def test_empty(bus):
    assert prune_channel(bus,'a',before=0,confirmed=True)=={'selected':0,'deleted':0}

def test_invalid_confirmation(bus):
    with pytest.raises(ValueError):prune_channel(bus,'a',before=10,confirmed=1)

def test_invalid_cursor(bus):
    with pytest.raises(ValueError):prune_channel(bus,'a',before=10,after=True)

def test_invalid_channel(bus):
    with pytest.raises(ValueError):prune_channel(bus,'a'+chr(10),before=10)
