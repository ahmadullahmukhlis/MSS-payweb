from pyweb.distributed import DistributedScheduler

def test_names():
    s=DistributedScheduler(None)
    cb=lambda:None
    s.every('a',10,cb)
    s.every('b',20,cb)
    assert s.names()==('a','b')

def test_has():
    s=DistributedScheduler(None)
    cb=lambda:None
    s.every('a',10,cb)
    s.every('b',20,cb)
    assert s.has('a')

def test_interval():
    s=DistributedScheduler(None)
    cb=lambda:None
    s.every('a',10,cb)
    s.every('b',20,cb)
    assert s.interval('b')==20

def test_catalog():
    s=DistributedScheduler(None)
    cb=lambda:None
    s.every('a',10,cb)
    s.every('b',20,cb)
    assert s.catalog()['a']=={'seconds':10}

def test_register_if_missing():
    s=DistributedScheduler(None)
    cb=lambda:None
    s.every('a',10,cb)
    s.every('b',20,cb)
    assert not s.register_if_missing('a',5,cb)

def test_reschedule():
    s=DistributedScheduler(None)
    cb=lambda:None
    s.every('a',10,cb)
    s.every('b',20,cb)
    assert s.reschedule('a',5) is None and s.interval('a')==5

def test_clear():
    s=DistributedScheduler(None)
    cb=lambda:None
    s.every('a',10,cb)
    s.every('b',20,cb)
    assert s.clear()==2

def test_slot():
    s=DistributedScheduler(None)
    cb=lambda:None
    s.every('a',10,cb)
    s.every('b',20,cb)
    assert s.slot('a',25)==2

def test_next_slot():
    s=DistributedScheduler(None)
    cb=lambda:None
    s.every('a',10,cb)
    s.every('b',20,cb)
    assert s.next_slot('a',25)==30

def test_forget_many():
    s=DistributedScheduler(None)
    cb=lambda:None
    s.every('a',10,cb)
    s.every('b',20,cb)
    assert s.forget_many(['a','x'])==1
