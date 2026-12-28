from pyweb.auth_route_guard_registry import GuardProfiles

def test_names():
    from pyweb.auth_guards import AuthManager
    from unittest.mock import Mock
    manager=Mock(spec=AuthManager);manager.guards={'web':object(),'api':object()};manager.require=Mock(return_value=lambda:None)
    p=GuardProfiles(manager,{'default':['web'],'service':['api']})
    assert p.names()==('default','service')

def test_has():
    from pyweb.auth_guards import AuthManager
    from unittest.mock import Mock
    manager=Mock(spec=AuthManager);manager.guards={'web':object(),'api':object()};manager.require=Mock(return_value=lambda:None)
    p=GuardProfiles(manager,{'default':['web'],'service':['api']})
    assert p.has('service')

def test_guards():
    from pyweb.auth_guards import AuthManager
    from unittest.mock import Mock
    manager=Mock(spec=AuthManager);manager.guards={'web':object(),'api':object()};manager.require=Mock(return_value=lambda:None)
    p=GuardProfiles(manager,{'default':['web'],'service':['api']})
    assert p.guards('default')==('web',)

def test_catalog():
    from pyweb.auth_guards import AuthManager
    from unittest.mock import Mock
    manager=Mock(spec=AuthManager);manager.guards={'web':object(),'api':object()};manager.require=Mock(return_value=lambda:None)
    p=GuardProfiles(manager,{'default':['web'],'service':['api']})
    assert p.catalog()['service']==('api',)

def test_with_profile():
    from pyweb.auth_guards import AuthManager
    from unittest.mock import Mock
    manager=Mock(spec=AuthManager);manager.guards={'web':object(),'api':object()};manager.require=Mock(return_value=lambda:None)
    p=GuardProfiles(manager,{'default':['web'],'service':['api']})
    assert p.with_profile('all',['web','api']).guards('all')==('web','api')

def test_without_profile():
    from pyweb.auth_guards import AuthManager
    from unittest.mock import Mock
    manager=Mock(spec=AuthManager);manager.guards={'web':object(),'api':object()};manager.require=Mock(return_value=lambda:None)
    p=GuardProfiles(manager,{'default':['web'],'service':['api']})
    assert not p.without_profile('service').has('service')

def test_merge():
    from pyweb.auth_guards import AuthManager
    from unittest.mock import Mock
    manager=Mock(spec=AuthManager);manager.guards={'web':object(),'api':object()};manager.require=Mock(return_value=lambda:None)
    p=GuardProfiles(manager,{'default':['web'],'service':['api']})
    assert p.merge(GuardProfiles(manager,{'all':['web','api']})).has('all')

def test_profiles_for():
    from pyweb.auth_guards import AuthManager
    from unittest.mock import Mock
    manager=Mock(spec=AuthManager);manager.guards={'web':object(),'api':object()};manager.require=Mock(return_value=lambda:None)
    p=GuardProfiles(manager,{'default':['web'],'service':['api']})
    assert p.profiles_for('api')==('service',)

def test_dependency_many():
    from pyweb.auth_guards import AuthManager
    from unittest.mock import Mock
    manager=Mock(spec=AuthManager);manager.guards={'web':object(),'api':object()};manager.require=Mock(return_value=lambda:None)
    p=GuardProfiles(manager,{'default':['web'],'service':['api']})
    manager.require_names.side_effect=lambda *names:tuple(names)
    dependency=p.dependency_many(['default'])['default']
    assert callable(dependency)
    manager.require.assert_called_once_with('web')
    assert dependency.__pyweb_guard_contract__==(manager,'required',('web',))

def test_combined():
    from pyweb.auth_guards import AuthManager
    from unittest.mock import Mock
    manager=Mock(spec=AuthManager);manager.guards={'web':object(),'api':object()};manager.require=Mock(return_value=lambda:None)
    p=GuardProfiles(manager,{'default':['web'],'service':['api']})
    assert p.combined('all','default','service').guards('all')==('web','api')
