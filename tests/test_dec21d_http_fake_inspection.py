from pyweb.http_service_fake_transport import HttpFake

def test_pending_count():
    import httpx
    with HttpFake('https://example.test') as f:
        f.respond('GET','/a',json={'ok':True})
        f.service.get('/a')
        f.respond('GET','/b',json={'ok':True})
        assert f.pending_count()==1

def test_pending_routes():
    import httpx
    with HttpFake('https://example.test') as f:
        f.respond('GET','/a',json={'ok':True})
        f.service.get('/a')
        f.respond('GET','/b',json={'ok':True})
        assert f.pending_routes()==(('GET','https://example.test/b',1),)

def test_assert_nothing_sent():
    import httpx
    with HttpFake('https://example.test') as f:
        f.respond('GET','/a',json={'ok':True})
        f.service.get('/a')
        f.respond('GET','/b',json={'ok':True})
        assert f.clear_requests() is None and f.assert_nothing_sent() is None

def test_assert_total():
    import httpx
    with HttpFake('https://example.test') as f:
        f.respond('GET','/a',json={'ok':True})
        f.service.get('/a')
        f.respond('GET','/b',json={'ok':True})
        assert f.assert_total(1) is None

def test_first_request():
    import httpx
    with HttpFake('https://example.test') as f:
        f.respond('GET','/a',json={'ok':True})
        f.service.get('/a')
        f.respond('GET','/b',json={'ok':True})
        assert f.first_request().url.path=='/a'

def test_assert_query():
    import httpx
    with HttpFake('https://example.test') as f:
        f.respond('GET','/a',json={'ok':True})
        f.service.get('/a')
        f.respond('GET','/b',json={'ok':True})
        assert f.assert_query('GET','/a',[]) is None

def test_assert_body():
    import httpx
    with HttpFake('https://example.test') as f:
        f.respond('GET','/a',json={'ok':True})
        f.service.get('/a')
        f.respond('GET','/b',json={'ok':True})
        assert f.assert_body('GET','/a',b'') is None

def test_assert_header_missing():
    import httpx
    with HttpFake('https://example.test') as f:
        f.respond('GET','/a',json={'ok':True})
        f.service.get('/a')
        f.respond('GET','/b',json={'ok':True})
        assert f.assert_header_missing('GET','/a','authorization') is None

def test_assert_only_paths():
    import httpx
    with HttpFake('https://example.test') as f:
        f.respond('GET','/a',json={'ok':True})
        f.service.get('/a')
        f.respond('GET','/b',json={'ok':True})
        assert f.assert_only_paths('/a') is None

def test_clear_responses():
    import httpx
    with HttpFake('https://example.test') as f:
        f.respond('GET','/a',json={'ok':True})
        f.service.get('/a')
        f.respond('GET','/b',json={'ok':True})
        assert f.clear_responses()==1 and f.pending_count()==0
