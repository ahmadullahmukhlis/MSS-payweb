from pyweb.queue_retry_schedule_contract import *

def test_retry_count():
    assert retry_count(RetrySchedule((2,4,8))) == 3


def test_retry_max_attempts():
    assert retry_max_attempts(RetrySchedule((2,4,8))) == 4


def test_retry_delay():
    assert retry_delay(RetrySchedule((2,4)),2) == 4


def test_retry_allowed():
    assert retry_allowed(RetrySchedule((2,4)),3) == False


def test_retry_remaining():
    assert retry_remaining(RetrySchedule((2,4,8)),2) == 2


def test_retry_wait_total():
    assert retry_wait_total(RetrySchedule((2,4,8))) == 14


def test_retry_elapsed():
    assert retry_elapsed(RetrySchedule((2,4,8)),3) == 6


def test_retry_due_at():
    assert retry_due_at(RetrySchedule((2,4)),2,100) == 104


def test_retry_fixed():
    assert retry_fixed(3,5) == RetrySchedule((5,5,5))


def test_retry_exponential():
    assert retry_exponential(4,2,2,5) == RetrySchedule((2,4,5,5))
