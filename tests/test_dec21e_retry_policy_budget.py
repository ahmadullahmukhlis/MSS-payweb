from pyweb.retry_policy import RetryPolicy

def test_total_delay():
    p=RetryPolicy(attempts=4,initial=2,maximum=5)
    assert p.total_delay()==11

def test_elapsed_before():
    p=RetryPolicy(attempts=4,initial=2,maximum=5)
    assert p.elapsed_before(3)==6

def test_remaining_delay():
    p=RetryPolicy(attempts=4,initial=2,maximum=5)
    assert p.remaining_delay(3)==5

def test_within_budget():
    p=RetryPolicy(attempts=4,initial=2,maximum=5)
    assert p.within_budget(11) and not p.within_budget(10)

def test_attempts_within():
    p=RetryPolicy(attempts=4,initial=2,maximum=5)
    assert p.attempts_within(6)==3

def test_limited():
    p=RetryPolicy(attempts=4,initial=2,maximum=5)
    assert p.limited(6).attempts==3

def test_jittered():
    p=RetryPolicy(attempts=4,initial=2,maximum=5)
    assert p.jittered(2,.5)==2

def test_jitter_schedule():
    p=RetryPolicy(attempts=4,initial=2,maximum=5)
    assert p.jitter_schedule([0,.5,1])==(0,2,5)

def test_with_attempts():
    p=RetryPolicy(attempts=4,initial=2,maximum=5)
    assert p.with_attempts(1).schedule()==()

def test_with_bounds():
    p=RetryPolicy(attempts=4,initial=2,maximum=5)
    assert p.with_bounds(1,3).schedule()==(1,2,3)
