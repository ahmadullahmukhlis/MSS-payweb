import pytest
from pyweb.scheduler_bounded_catchup import catchup_plan
def run(**kw):
    opts=dict(last_slot=0,now=35,period=10)
    opts.update(kw)
    return catchup_plan('job',**opts)

def test_missed_slots():
    assert run().slots==(10,20,30)

def test_next_slot():
    assert run().next_slot==40

def test_no_missed():
    assert run(now=9).slots==()

def test_exact_boundary():
    assert run(now=10).slots==(10,)

def test_latest_limit():
    assert run(maximum=2).slots==(20,30)

def test_oldest_limit():
    assert run(maximum=2,strategy='oldest').slots==(10,20)

def test_skipped_count():
    assert run(maximum=1).skipped==2

def test_invalid_period():
    with pytest.raises(ValueError): run(period=0)

def test_future_watermark():
    with pytest.raises(ValueError): run(last_slot=40)

def test_jitter_never_future():
    from pyweb.scheduler_deterministic_jitter import jittered_slot
    assert all(jittered_slot('job',s,10)<=35 for s in run(jitter=10).slots)
