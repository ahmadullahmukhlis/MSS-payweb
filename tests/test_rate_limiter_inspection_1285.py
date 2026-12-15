from pyweb.services import RateLimiter

def test_remaining_does_not_consume_permits(monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.services.time.monotonic",lambda:clock[0])
    limiter=RateLimiter(2,10,max_keys=1)
    assert limiter.remaining("a")==2
    assert limiter.allow("a")
    assert limiter.remaining("a")==1
    assert limiter.remaining("b")==0
    assert limiter.allow("a")
    assert limiter.remaining("a")==0
    clock[0]=110
    assert limiter.remaining("a")==2
    assert limiter.remaining("b")==2
