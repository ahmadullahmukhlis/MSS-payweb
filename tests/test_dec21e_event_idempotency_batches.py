from pyweb.event_idempotency_store import EventIdempotencyStore

def test_contains_many():
    s=EventIdempotencyStore(4);s.record('a','1');s.record('b','1')
    assert s.contains_many('a',['1','2'])=={'1':True,'2':False}

def test_record_many():
    s=EventIdempotencyStore(4);s.record('a','1');s.record('b','1')
    assert s.record_many('a',['1','2'])==('2',)

def test_forget_many():
    s=EventIdempotencyStore(4);s.record('a','1');s.record('b','1')
    assert s.forget_many('a',['1','2'])==1

def test_consumer_ids():
    s=EventIdempotencyStore(4);s.record('a','1');s.record('b','1')
    assert s.consumer_ids('a')==('1',)

def test_consumer_count():
    s=EventIdempotencyStore(4);s.record('a','1');s.record('b','1')
    assert s.consumer_count('a')==1

def test_forget_consumer():
    s=EventIdempotencyStore(4);s.record('a','1');s.record('b','1')
    assert s.forget_consumer('a')==1 and s.contains('b','1')

def test_clear():
    s=EventIdempotencyStore(4);s.record('a','1');s.record('b','1')
    assert s.clear()==2 and len(s)==0

def test_remaining():
    s=EventIdempotencyStore(4);s.record('a','1');s.record('b','1')
    assert s.remaining()==2

def test_resize():
    s=EventIdempotencyStore(4);s.record('a','1');s.record('b','1')
    assert s.resize(1)==(('a','1'),)

def test_missing():
    s=EventIdempotencyStore(4);s.record('a','1');s.record('b','1')
    assert s.missing('a',['1','2'])==('2',)
