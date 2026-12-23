from pyweb.queue_retry_schedule_contract import *
S=RetrySchedule((1,2,4))
def test_retry_validate_budget():
    assert retry_validate_budget(S)==S

def test_retry_limit_wait():
    assert retry_limit_wait(S,3).delays==(1,2)

def test_retry_deadline_schedule():
    assert retry_deadline_schedule(S,10,13).delays==(1,2)

def test_retry_timestamps():
    assert retry_timestamps(S,10)==(11,13,17)

def test_retry_slice():
    assert retry_slice(S,start_attempt=2,maximum=1).delays==(2,)

def test_retry_cap():
    assert retry_cap(S,2).delays==(1,2,2)

def test_retry_linear():
    assert retry_linear(3,1,2).delays==(1,3,5)

def test_retry_deterministic_jitter():
    assert retry_deterministic_jitter(S,"a")==retry_deterministic_jitter(S,"a")

def test_retry_schedule_report():
    assert retry_schedule_report(S)["last"]==7

def test_retry_require_deadline():
    assert retry_require_deadline(S,0,7)==(1,3,7)
