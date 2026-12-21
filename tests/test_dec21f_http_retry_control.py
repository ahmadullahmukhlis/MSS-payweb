from pyweb.http_retry_policy import RetryPolicy

def test_retryable():
    p=RetryPolicy()
    assert p.retryable('get',503) and not p.retryable('POST',503)

def test_delay_for():
    p=RetryPolicy()
    assert p.delay_for(2)==.5

def test_schedule():
    p=RetryPolicy()
    assert p.schedule()==(.25,.5)

def test_total_delay():
    p=RetryPolicy()
    assert p.total_delay()==.75

def test_with_attempts():
    p=RetryPolicy()
    assert p.with_attempts(1).schedule()==()

def test_with_statuses():
    p=RetryPolicy()
    assert p.with_statuses({500}).retryable('GET',500)

def test_with_methods():
    p=RetryPolicy()
    assert p.with_methods({'PUT'}).retryable('PUT',503)

def test_with_retry_after():
    p=RetryPolicy()
    assert p.with_retry_after().delay_for(1,header='2')==2

def test_within_budget():
    p=RetryPolicy()
    assert not p.within_budget(.5)

def test_execute_bounded():
    p=RetryPolicy()
    assert p.execute_bounded('GET',lambda:type('R',(),{'status_code':503,'headers':{}})(),max_wait=0).status_code==503
