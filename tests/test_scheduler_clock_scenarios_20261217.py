import pytest
from pyweb import testing_scheduler_manual_clock as m
from datetime import datetime,timezone
class Scheduler:
    def tick(self,*,now):return now

def test_from_datetime():
    assert m.ManualClock.from_datetime(datetime(1970,1,1,tzinfo=timezone.utc))()==0

def test_as_datetime():
    assert m.ManualClock(60).as_datetime().minute==1

def test_advance_to():
    assert m.ManualClock(5).advance_to(8)==8

def test_advance_minutes():
    assert m.ManualClock().advance_minutes(2)==120

def test_advance_hours():
    assert m.ManualClock().advance_hours(2)==7200

def test_fork():
    c=m.ManualClock(1);f=c.fork();f.advance(2);assert c()==1 and f()==3

def test_elapsed_since():
    assert m.ManualClock(10).elapsed_since(4)==6

def test_advance_and_tick():
    assert m.ManualClock().advance_and_tick(Scheduler(),3)==3

def test_tick_sequence():
    assert m.ManualClock().tick_sequence(Scheduler(),[2,3])==(2,5)

def test_tick_until():
    assert m.ManualClock().tick_until(Scheduler(),5,2)==(2,4,5)
