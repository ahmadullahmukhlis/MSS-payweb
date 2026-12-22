from pyweb import scheduler_bounded_jitter as m
from datetime import datetime,timezone,timedelta
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)
rows={'a':now+timedelta(seconds=3),'b':now+timedelta(seconds=5)}

def test_jitter_deadline_plan():
    assert all(v<=rows[k] for k,v in m.jitter_deadline_plan(rows,now,20).items())

def test_jitter_deadline_offsets():
    assert all(0<=v<=5 for v in m.jitter_deadline_offsets(rows,now,20).values())

def test_jitter_deadline_slack():
    assert all(v>=0 for v in m.jitter_deadline_slack(rows,now,20).values())

def test_jitter_verify_plan():
    assert m.jitter_verify_plan(m.jitter_deadline_plan(rows,now,2),rows,now,2)==m.jitter_deadline_plan(rows,now,2)

def test_jitter_offset_histogram():
    assert m.jitter_offset_histogram(['a','b'],now,0)=={0:2}

def test_jitter_max_concurrency():
    assert m.jitter_max_concurrency(['a','b'],now,0)==2

def test_jitter_require_concurrency():
    assert len(m.jitter_require_concurrency(['a','b'],now,0,capacity=2))==2

def test_jitter_minimum_offset():
    assert m.jitter_minimum_offset(['a'],now,0)==0

def test_jitter_mean_offset():
    assert m.jitter_mean_offset(['a','b'],now,0)==0

def test_jitter_capacity_report():
    assert not m.jitter_capacity_report(['a','b'],now,0,capacity=1)['ready']

def test_concurrency_denial():
    with pytest.raises(ValueError): m.jitter_require_concurrency(['a','b'],now,0,capacity=1)
