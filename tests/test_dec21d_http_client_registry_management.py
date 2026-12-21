from pyweb.http_client_registry import HttpClients

def test_register_many():
    from pyweb.http_client import ServiceHttp
    r=HttpClients()
    factory=lambda:ServiceHttp('https://example.test')
    r.register('a',factory)
    assert r.register_many({'b':factory}).has('b')

def test_register_if_missing():
    from pyweb.http_client import ServiceHttp
    r=HttpClients()
    factory=lambda:ServiceHttp('https://example.test')
    r.register('a',factory)
    assert not r.register_if_missing('a',factory) and r.register_if_missing('b',factory)

def test_resolved_names():
    from pyweb.http_client import ServiceHttp
    r=HttpClients()
    factory=lambda:ServiceHttp('https://example.test')
    r.register('a',factory)
    assert r.resolved_names()==()

def test_unresolved_names():
    from pyweb.http_client import ServiceHttp
    r=HttpClients()
    factory=lambda:ServiceHttp('https://example.test')
    r.register('a',factory)
    assert r.unresolved_names()==('a',)

def test_require_names():
    from pyweb.http_client import ServiceHttp
    r=HttpClients()
    factory=lambda:ServiceHttp('https://example.test')
    r.register('a',factory)
    assert r.require_names(['a'])==('a',)

def test_close_many():
    from pyweb.http_client import ServiceHttp
    r=HttpClients()
    factory=lambda:ServiceHttp('https://example.test')
    r.register('a',factory)
    assert r.close_many(['a'])=={'a':False}

def test_unregister_many():
    from pyweb.http_client import ServiceHttp
    r=HttpClients()
    factory=lambda:ServiceHttp('https://example.test')
    r.register('a',factory)
    assert r.unregister_many(['a'])=={'a':True} and not r.has('a')

def test_replace_factory():
    from pyweb.http_client import ServiceHttp
    r=HttpClients()
    factory=lambda:ServiceHttp('https://example.test')
    r.register('a',factory)
    assert r.replace_factory('a',factory).has('a')

def test_clear():
    from pyweb.http_client import ServiceHttp
    r=HttpClients()
    factory=lambda:ServiceHttp('https://example.test')
    r.register('a',factory)
    assert (r.clear() is None) and r.names()==()

def test_is_empty():
    from pyweb.http_client import ServiceHttp
    r=HttpClients()
    factory=lambda:ServiceHttp('https://example.test')
    r.register('a',factory)
    assert not r.is_empty()
