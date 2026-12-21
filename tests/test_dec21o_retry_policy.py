import pytest
from pyweb.retry_policy import RetryPolicy as R
def test_delay(): assert R().delay_after_attempt(1) == 1 and R().delay_after_attempt(3) is None
def test_offsets(): assert R().attempt_offsets() == (0,1,3)
def test_remaining(): assert R().remaining_attempts(2) == 1
def test_next(): assert R().next_retry_offset(2) == 3 and R().next_retry_offset(3) is None
def test_execution_budget(): assert R().execution_budget(2) == 9
def test_attempts_fitting(): assert R().attempts_fitting(6,2) == 2 and R().attempts_fitting(1,2) == 0
def test_equal_jitter(): assert R().equal_jitter(2,.5) == 1.5
def test_cap(): assert R(attempts=5,initial=1,maximum=2).capped_delay_count() == 3
def test_timeline(): assert R().retry_timeline(10) == (10,11,13)
def test_deadline():
    assert R().can_retry_before(1,10,11) and not R().can_retry_before(2,10,11)
    with pytest.raises(ValueError): R().can_retry_before(0,10,11)
