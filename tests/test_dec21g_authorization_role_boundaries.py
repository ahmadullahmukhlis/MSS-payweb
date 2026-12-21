from pyweb.security_route_role_dependency import role_inventory, has_roles, role_difference, role_changes, restrict_roles, role_decision, require_all_roles, role_policy, role_subset, role_assignment_report

def test_role_inventory():
    assert role_inventory(['admin','admin'])==frozenset({'admin'})


def test_has_roles():
    assert has_roles(['admin'],['admin'])


def test_role_difference():
    assert role_difference(['read'],['admin'])==('admin',)


def test_role_changes():
    assert role_changes(['read'],['admin'])['added']==('admin',)


def test_restrict_roles():
    assert restrict_roles(['admin','read'],['read'])==('read',)


def test_role_decision():
    assert role_decision(['read'],['admin'])['allowed'] is False


def test_require_all_roles():
    assert callable(require_all_roles(type('Auth',(),{'current_user':lambda:None})(),lambda s,u:[],'admin'))


def test_role_policy():
    assert role_policy(['read'])(['read'])


def test_role_subset():
    assert role_subset(['read'],['read','admin'])==('read',)


def test_role_assignment_report():
    assert role_assignment_report(['read'],['admin'],['admin'])['removed']==('read',)
