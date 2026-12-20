import pytest
from pyweb.retry_deadline_admission import retry_decision
def run(**changes):
    opts=dict(attempt=1,maximum_attempts=3,elapsed=0,budget=10,base=1,cap=5,status=503,idempotent=True)
    opts.update(changes)
    return retry_decision(**opts)

def test_first_delay():
    assert run().delay==1

def test_exponential():
    assert run(attempt=2).delay==2

def test_non_idempotent():
    assert run(idempotent=False).reason=='non_idempotent'

def test_nonretryable():
    assert run(status=400).reason=='status'

def test_attempt_limit():
    assert run(attempt=3).delay is None

def test_server_delay():
    assert run(retry_after=4).delay==4

def test_server_cap():
    assert run(retry_after=6).reason=='server_delay_exceeds_cap'

def test_deadline():
    assert run(elapsed=9.5).reason=='deadline'

def test_execution_reserve():
    assert run(elapsed=8,minimum_attempt_time=2).reason=='deadline'

def test_invalid_timing():
    with pytest.raises(ValueError): run(budget=float('inf'))
