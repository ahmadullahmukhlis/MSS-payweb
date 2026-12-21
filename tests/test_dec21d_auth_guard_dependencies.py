from pyweb.auth_guards import AuthManager

def test_catalog():
    from pyweb.auth_guards import Principal,CallbackGuard
    m=AuthManager().register('api',CallbackGuard(lambda r:Principal(1,{'email':'a@example.test'}))).register('guest',CallbackGuard(lambda r:None))
    assert m.catalog()['api']['default']

def test_require_names():
    from pyweb.auth_guards import Principal,CallbackGuard
    m=AuthManager().register('api',CallbackGuard(lambda r:Principal(1,{'email':'a@example.test'}))).register('guest',CallbackGuard(lambda r:None))
    assert m.require_names('api','guest')==('api','guest')

def test_resolve_checked():
    from pyweb.auth_guards import Principal,CallbackGuard
    m=AuthManager().register('api',CallbackGuard(lambda r:Principal(1,{'email':'a@example.test'}))).register('guest',CallbackGuard(lambda r:None))
    assert m.resolve_checked(None,'api').id==1

def test_require_principal():
    from pyweb.auth_guards import Principal,CallbackGuard
    m=AuthManager().register('api',CallbackGuard(lambda r:Principal(1,{'email':'a@example.test'}))).register('guest',CallbackGuard(lambda r:None))
    assert m.require_principal('api')(None).id==1

def test_optional_principal():
    from pyweb.auth_guards import Principal,CallbackGuard
    m=AuthManager().register('api',CallbackGuard(lambda r:Principal(1,{'email':'a@example.test'}))).register('guest',CallbackGuard(lambda r:None))
    assert m.optional_principal('guest')(None) is None

def test_require_id():
    from pyweb.auth_guards import Principal,CallbackGuard
    m=AuthManager().register('api',CallbackGuard(lambda r:Principal(1,{'email':'a@example.test'}))).register('guest',CallbackGuard(lambda r:None))
    assert m.require_id('api')(None)==1

def test_require_attribute():
    from pyweb.auth_guards import Principal,CallbackGuard
    m=AuthManager().register('api',CallbackGuard(lambda r:Principal(1,{'email':'a@example.test'}))).register('guest',CallbackGuard(lambda r:None))
    assert m.require_attribute('email','a@example.test','api')(None).id==1

def test_authorize():
    from pyweb.auth_guards import Principal,CallbackGuard
    m=AuthManager().register('api',CallbackGuard(lambda r:Principal(1,{'email':'a@example.test'}))).register('guest',CallbackGuard(lambda r:None))
    assert m.authorize(lambda p,r:p.id==1,'api')(None).id==1

def test_require_same_identity():
    from pyweb.auth_guards import Principal,CallbackGuard
    m=AuthManager().register('api',CallbackGuard(lambda r:Principal(1,{'email':'a@example.test'}))).register('guest',CallbackGuard(lambda r:None))
    assert m.require_same_identity('api')(None).id==1

def test_checked_guest():
    from pyweb.auth_guards import Principal,CallbackGuard
    m=AuthManager().register('api',CallbackGuard(lambda r:Principal(1,{'email':'a@example.test'}))).register('guest',CallbackGuard(lambda r:None))
    assert m.checked_guest('guest')(None) is None
