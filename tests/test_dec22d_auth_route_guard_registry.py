from pyweb.auth_route_guard_registry import *

def test_feature_1():
    from pyweb.auth_guards import CallbackGuard
    P=GuardProfiles(AuthManager().register('api',CallbackGuard(lambda _:None)),{'default':['api']})
    R={'index':{'profile':'default','mode':'required'}}
    assert route_guard_policy(P,R)==R

def test_feature_2():
    from pyweb.auth_guards import CallbackGuard
    P=GuardProfiles(AuthManager().register('api',CallbackGuard(lambda _:None)),{'default':['api']})
    R={'index':{'profile':'default','mode':'required'}}
    assert route_guard_inventory(P,R)['index']['guards']==('api',)

def test_feature_3():
    from pyweb.auth_guards import CallbackGuard
    P=GuardProfiles(AuthManager().register('api',CallbackGuard(lambda _:None)),{'default':['api']})
    R={'index':{'profile':'default','mode':'required'}}
    assert route_guard_require_modes(P,R,{'index':'required'})==R

def test_feature_4():
    from pyweb.auth_guards import CallbackGuard
    P=GuardProfiles(AuthManager().register('api',CallbackGuard(lambda _:None)),{'default':['api']})
    R={'index':{'profile':'default','mode':'required'}}
    assert route_guard_require_guards(P,R,{'index':['api']})['index']['mode']=='required'

def test_feature_5():
    from pyweb.auth_guards import CallbackGuard
    P=GuardProfiles(AuthManager().register('api',CallbackGuard(lambda _:None)),{'default':['api']})
    R={'index':{'profile':'default','mode':'required'}}
    assert route_guard_policy_changes(P,R,R)['changed']==()

def test_feature_6():
    from pyweb.auth_guards import CallbackGuard
    P=GuardProfiles(AuthManager().register('api',CallbackGuard(lambda _:None)),{'default':['api']})
    R={'index':{'profile':'default','mode':'required'}}
    assert route_guard_regressions(P,R,{'index':{'profile':'default','mode':'optional'}})==('index',)

def test_feature_7():
    from pyweb.auth_guards import CallbackGuard
    P=GuardProfiles(AuthManager().register('api',CallbackGuard(lambda _:None)),{'default':['api']})
    R={'index':{'profile':'default','mode':'required'}}
    assert route_guard_release_require(P,R,R)==R

def test_feature_8():
    from pyweb.auth_guards import CallbackGuard
    P=GuardProfiles(AuthManager().register('api',CallbackGuard(lambda _:None)),{'default':['api']})
    R={'index':{'profile':'default','mode':'required'}}
    assert 'index' in route_guard_dependency_map(P,R)

def test_feature_9():
    from pyweb.auth_guards import CallbackGuard
    P=GuardProfiles(AuthManager().register('api',CallbackGuard(lambda _:None)),{'default':['api']})
    R={'index':{'profile':'default','mode':'required'}}
    assert route_guard_summary(P,R)=={'required':1}

def test_feature_10():
    from pyweb.auth_guards import CallbackGuard
    P=GuardProfiles(AuthManager().register('api',CallbackGuard(lambda _:None)),{'default':['api']})
    R={'index':{'profile':'default','mode':'required'}}
    assert len(route_guard_policy_digest(P,R))==64
