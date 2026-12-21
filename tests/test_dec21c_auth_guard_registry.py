from pyweb.auth_guards import AuthManager

def test_names():
    from pyweb.auth_guards import CallbackGuard, Principal
    manager=AuthManager()
    manager.register('api',CallbackGuard(lambda request: Principal(7,{'email':'a@example.test'})))
    manager.register('web',CallbackGuard(lambda request: None))
    assert manager.names()==('api','web')

def test_has():
    from pyweb.auth_guards import CallbackGuard, Principal
    manager=AuthManager()
    manager.register('api',CallbackGuard(lambda request: Principal(7,{'email':'a@example.test'})))
    manager.register('web',CallbackGuard(lambda request: None))
    assert manager.has('api')

def test_guard():
    from pyweb.auth_guards import CallbackGuard, Principal
    manager=AuthManager()
    manager.register('api',CallbackGuard(lambda request: Principal(7,{'email':'a@example.test'})))
    manager.register('web',CallbackGuard(lambda request: None))
    assert manager.guard() is manager.guards['api']

def test_set_default():
    from pyweb.auth_guards import CallbackGuard, Principal
    manager=AuthManager()
    manager.register('api',CallbackGuard(lambda request: Principal(7,{'email':'a@example.test'})))
    manager.register('web',CallbackGuard(lambda request: None))
    assert manager.set_default('web').default=='web'

def test_register_if_missing():
    from pyweb.auth_guards import CallbackGuard, Principal
    manager=AuthManager()
    manager.register('api',CallbackGuard(lambda request: Principal(7,{'email':'a@example.test'})))
    manager.register('web',CallbackGuard(lambda request: None))
    assert manager.register_if_missing('new',CallbackGuard(lambda r:None))

def test_unregister():
    from pyweb.auth_guards import CallbackGuard, Principal
    manager=AuthManager()
    manager.register('api',CallbackGuard(lambda request: Principal(7,{'email':'a@example.test'})))
    manager.register('web',CallbackGuard(lambda request: None))
    assert manager.unregister('web') and not manager.has('web')

def test_check():
    from pyweb.auth_guards import CallbackGuard, Principal
    manager=AuthManager()
    manager.register('api',CallbackGuard(lambda request: Principal(7,{'email':'a@example.test'})))
    manager.register('web',CallbackGuard(lambda request: None))
    assert manager.check(None)

def test_is_guest():
    from pyweb.auth_guards import CallbackGuard, Principal
    manager=AuthManager()
    manager.register('api',CallbackGuard(lambda request: Principal(7,{'email':'a@example.test'})))
    manager.register('web',CallbackGuard(lambda request: None))
    assert manager.is_guest(None,'web')

def test_identity():
    from pyweb.auth_guards import CallbackGuard, Principal
    manager=AuthManager()
    manager.register('api',CallbackGuard(lambda request: Principal(7,{'email':'a@example.test'})))
    manager.register('web',CallbackGuard(lambda request: None))
    assert manager.identity(None)==7

def test_public_identity():
    from pyweb.auth_guards import CallbackGuard, Principal
    manager=AuthManager()
    manager.register('api',CallbackGuard(lambda request: Principal(7,{'email':'a@example.test'})))
    manager.register('web',CallbackGuard(lambda request: None))
    assert manager.public_identity(None)=={'id':7,'email':'a@example.test'}
