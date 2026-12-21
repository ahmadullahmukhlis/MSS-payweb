from pyweb.services import RateLimiter

def test_attempts():
    limiter=RateLimiter(3,60)
    assert limiter.attempts('a')==0

def test_too_many_attempts():
    limiter=RateLimiter(3,60)
    assert not limiter.too_many_attempts('a')

def test_retry_after():
    limiter=RateLimiter(3,60)
    assert limiter.retry_after('a')==0

def test_allow_many():
    limiter=RateLimiter(3,60)
    assert limiter.allow_many('a',2) and limiter.remaining('a')==1 and not limiter.allow_many('a',2)

def test_clear_many():
    limiter=RateLimiter(3,60)
    assert limiter.allow('a') and limiter.clear_many(['a','b'])==1

def test_prune():
    limiter=RateLimiter(3,60)
    assert limiter.prune()==0

def test_active_key_count():
    limiter=RateLimiter(3,60)
    assert limiter.allow('a') and limiter.active_key_count()==1

def test_remaining_many():
    limiter=RateLimiter(3,60)
    assert limiter.allow('a') and limiter.remaining_many(['a','b'])=={'a':2,'b':3}

def test_reset_all():
    limiter=RateLimiter(3,60)
    assert limiter.allow('a') and limiter.reset_all()==1 and limiter.remaining('a')==3

def test_attempt():
    limiter=RateLimiter(3,60)
    assert limiter.attempt('a',lambda:42)==(True,42)
