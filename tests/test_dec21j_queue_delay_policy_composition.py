from datetime import datetime,timedelta,timezone
from pyweb.queue_named_delay_policy import JobDelay,ScheduledAdmission
class Fake(ScheduledAdmission):
    def __init__(self): self.rules={'x':JobDelay(1,3)}
    def dispatch(self,*args,delay,**kwargs): return delay
def _dispatch(fn,a): return fn(Fake(),1,'x',a+timedelta(seconds=2),now=a)

from pyweb.queue_named_delay_policy import validated_delay, delay_intersection, delay_document, delay_from_document, delay_permits, delay_at, delay_registry, delay_restrict, delay_plan, dispatch_at

def test_validated_delay():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    assert validated_delay(JobDelay(1,2))==JobDelay(1,2)


def test_delay_intersection():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    assert delay_intersection(JobDelay(1,5),JobDelay(3,7))==JobDelay(3,5)


def test_delay_document():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    assert delay_document(JobDelay(1,2))=={'minimum':1,'maximum':2}


def test_delay_from_document():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    assert delay_from_document({'minimum':1,'maximum':2})==JobDelay(1,2)


def test_delay_permits():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    assert not delay_permits(JobDelay(1,2),True)


def test_delay_at():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    assert delay_at(JobDelay(1,3),a+timedelta(seconds=2),now=a)==2


def test_delay_registry():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    assert delay_registry({'x':{'minimum':1,'maximum':2}})=={'x':JobDelay(1,2)}


def test_delay_restrict():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    assert delay_restrict({'x':JobDelay(1,5)},{'x':JobDelay(2,8)})=={'x':JobDelay(2,5)}


def test_delay_plan():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    assert delay_plan({'x':JobDelay(1,2)},{'x':2})=={'x':2}


def test_dispatch_at():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    assert _dispatch(dispatch_at,a)==2
