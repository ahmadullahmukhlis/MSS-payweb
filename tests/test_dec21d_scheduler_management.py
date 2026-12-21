from pyweb.services import Scheduler

def test_scheduled():
    s=Scheduler()
    fn=lambda:None
    s.every(10,fn)
    assert s.scheduled(fn)

def test_count():
    s=Scheduler()
    fn=lambda:None
    s.every(10,fn)
    assert s.count()==1

def test_intervals():
    s=Scheduler()
    fn=lambda:None
    s.every(10,fn)
    assert s.intervals(fn)==(10,)

def test_forget():
    s=Scheduler()
    fn=lambda:None
    s.every(10,fn)
    assert s.forget(fn)==1 and not s.scheduled(fn)

def test_clear():
    s=Scheduler()
    fn=lambda:None
    s.every(10,fn)
    assert s.clear()==1 and s.count()==0

def test_next_due():
    s=Scheduler()
    fn=lambda:None
    s.every(10,fn)
    assert s.next_due()==0

def test_due_count():
    s=Scheduler()
    fn=lambda:None
    s.every(10,fn)
    assert s.due_count(0)==1

def test_inventory():
    s=Scheduler()
    fn=lambda:None
    s.every(10,fn)
    assert s.inventory()==({'interval':10,'next_due':0},)

def test_reschedule():
    s=Scheduler()
    fn=lambda:None
    s.every(10,fn)
    assert s.reschedule(fn,5)==1 and s.intervals(fn)==(5,)

def test_defer():
    s=Scheduler()
    fn=lambda:None
    s.every(10,fn)
    assert s.defer(fn,99)==1 and s.due_count(98)==0
