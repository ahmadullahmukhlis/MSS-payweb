from pyweb.event_consumer_checkpoint import ConsumerCheckpoint

def test_next_offset():
    c=ConsumerCheckpoint('worker',2)
    assert c.next_offset()==3

def test_acknowledge_many():
    c=ConsumerCheckpoint('worker',2)
    assert c.acknowledge_many([1,2,3,4]).offset==4

def test_pending_offsets():
    c=ConsumerCheckpoint('worker',2)
    assert c.pending_offsets(5)==(3,4,5)

def test_lag():
    c=ConsumerCheckpoint('worker',2)
    assert c.lag(5)==3

def test_caught_up():
    c=ConsumerCheckpoint('worker',2)
    assert c.caught_up(2)

def test_merge():
    c=ConsumerCheckpoint('worker',2)
    assert c.merge(ConsumerCheckpoint('worker',5)).offset==5

def test_compare():
    c=ConsumerCheckpoint('worker',2)
    assert c.compare(ConsumerCheckpoint('worker',3))==-1

def test_acknowledge_range():
    c=ConsumerCheckpoint('worker',2)
    assert c.acknowledge_range(3,8).offset==8

def test_to_json():
    c=ConsumerCheckpoint('worker',2)
    assert c.to_json()=='{"consumer":"worker","offset":2}'

def test_from_json():
    c=ConsumerCheckpoint('worker',2)
    assert ConsumerCheckpoint.from_json(c.to_json())==c
