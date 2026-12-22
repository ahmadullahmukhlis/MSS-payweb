from pyweb import scheduler_bounded_jitter as m
from datetime import datetime,timezone,timedelta
now=datetime(2026,1,1,tzinfo=timezone.utc)

def test_jitter_capacity_plan():
    assert len(m.jitter_capacity_plan(['a','b'],now,1,capacity=1)['scheduled'])==2

def test_jitter_capacity_verify():
    assert m.jitter_capacity_verify(m.jitter_capacity_plan(['a'],now,0,capacity=1),['a'],now,0,capacity=1)['scheduled']['a']==now

def test_jitter_capacity_require_complete():
    assert not m.jitter_capacity_require_complete(m.jitter_capacity_plan(['a'],now,0,capacity=1),['a'],now,0,capacity=1)['rejected']

def test_jitter_capacity_available():
    assert m.jitter_capacity_available(2,3)==9

def test_jitter_capacity_required():
    assert m.jitter_capacity_required(5,1)==3

def test_jitter_capacity_groups():
    assert m.jitter_capacity_groups(m.jitter_capacity_plan(['a'],now,0,capacity=1))=={now:('a',)}

def test_jitter_capacity_peak():
    assert m.jitter_capacity_peak(m.jitter_capacity_plan(['a','b'],now,1,capacity=1))==1

def test_jitter_capacity_report_plan():
    assert m.jitter_capacity_report_plan(m.jitter_capacity_plan(['a','b'],now,0,capacity=1))['rejected']==1

def test_jitter_capacity_offsets():
    assert m.jitter_capacity_offsets(m.jitter_capacity_plan(['a'],now,0,capacity=1),now)=={'a':0}

def test_jitter_capacity_admit():
    assert m.jitter_capacity_admit(['a'],now,0,capacity=1)['scheduled']=={'a':now}
