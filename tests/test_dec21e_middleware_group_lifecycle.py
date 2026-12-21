from pyweb.middleware_registry import MiddlewareRegistry

def test_is_group():
    r=MiddlewareRegistry()
    f=lambda app:app
    r.register('auth',f).register('audit',f).group('web',['auth','audit'])
    assert r.is_group('web')

def test_is_middleware():
    r=MiddlewareRegistry()
    f=lambda app:app
    r.register('auth',f).register('audit',f).group('web',['auth','audit'])
    assert r.is_middleware('auth')

def test_members():
    r=MiddlewareRegistry()
    f=lambda app:app
    r.register('auth',f).register('audit',f).group('web',['auth','audit'])
    assert r.members('web')==('auth','audit')

def test_referenced_by():
    r=MiddlewareRegistry()
    f=lambda app:app
    r.register('auth',f).register('audit',f).group('web',['auth','audit'])
    assert r.referenced_by('auth')==('web',)

def test_register_many():
    r=MiddlewareRegistry()
    f=lambda app:app
    r.register('auth',f).register('audit',f).group('web',['auth','audit'])
    assert r.register_many({'cache':f}).has('cache')

def test_replace():
    r=MiddlewareRegistry()
    f=lambda app:app
    r.register('auth',f).register('audit',f).group('web',['auth','audit'])
    assert r.replace('auth',f).factory('auth') is f

def test_replace_group():
    r=MiddlewareRegistry()
    f=lambda app:app
    r.register('auth',f).register('audit',f).group('web',['auth','audit'])
    assert r.replace_group('web',['audit']).expand(['web'])==('audit',)

def test_expand_unique():
    r=MiddlewareRegistry()
    f=lambda app:app
    r.register('auth',f).register('audit',f).group('web',['auth','audit'])
    assert r.expand_unique(['web','auth'])==('auth','audit')

def test_compose_unique():
    r=MiddlewareRegistry()
    f=lambda app:app
    r.register('auth',f).register('audit',f).group('web',['auth','audit'])
    assert r.compose_unique(f,['web','auth']) is f

def test_clear():
    r=MiddlewareRegistry()
    f=lambda app:app
    r.register('auth',f).register('audit',f).group('web',['auth','audit'])
    assert r.clear()==3 and not r.names()
