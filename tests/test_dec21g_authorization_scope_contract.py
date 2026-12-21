from pyweb.security_authorization_scope_boundary import scope_inventory, missing_scopes, has_all_scopes, has_any_scope, scope_intersection, scope_changes, restrict_scopes, require_scope_subset, scope_decision, require_any_scope

def test_scope_inventory():
    assert scope_inventory(['write','read'])==('read','write')


def test_missing_scopes():
    assert missing_scopes(['read'],['read','write'])==('write',)


def test_has_all_scopes():
    assert has_all_scopes(['read'],['read'])


def test_has_any_scope():
    assert not has_any_scope(['read'],['write'])


def test_scope_intersection():
    assert scope_intersection(['read','write'],['write'])==('write',)


def test_scope_changes():
    assert scope_changes(['read'],['write'])=={'added':('write',),'removed':('read',)}


def test_restrict_scopes():
    assert restrict_scopes(['read','admin'],['read'])==('read',)


def test_require_scope_subset():
    assert require_scope_subset(['read'],['read','write'])==('read',)


def test_scope_decision():
    assert scope_decision(['read'],['read','write'],match='any')['allowed']


def test_require_any_scope():
    assert callable(require_any_scope(type('Auth',(),{'current_user':lambda:None})(),lambda s,u:['read'],'read'))
