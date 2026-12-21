from pyweb.testing_scheduler_manual_clock import ManualClock

def test_advance_days():
    c=ManualClock(0)
    assert c.advance_days(1)==86400

def test_deadline():
    c=ManualClock(0)
    assert c.deadline(10)==10

def test_remaining_until():
    c=ManualClock(0)
    assert c.remaining_until(10)==10

def test_expired():
    c=ManualClock(0)
    assert c.expired(0)

def test_advance_to_datetime():
    c=ManualClock(0)
    assert c.advance_to_datetime(c.as_datetime())==0

def test_advance_to_next_minute():
    c=ManualClock(0)
    assert c.advance_to_next_minute()==60

def test_advance_to_next_hour():
    c=ManualClock(0)
    assert c.advance_to_next_hour()==3600

def test_tick_at():
    c=ManualClock(0)
    assert c.tick_at(type('S',(),{'tick':lambda self,now:now})(),5)==5

def test_tick_many_at():
    c=ManualClock(0)
    assert c.tick_many_at(type('S',(),{'tick':lambda self,now:now})(),[1,2])==[1,2]

def test_seconds_since_epoch():
    c=ManualClock(0)
    assert c.seconds_since_epoch()==0
