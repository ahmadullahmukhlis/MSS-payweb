from pyweb.security_authorization_policy_composition import deny_unless,not_policy,named_policies,evaluate_policies,require_named,require_any_named,policy_decision,conditional_policy,observed_policy,policy_dependency

def test_deny_unless():
    assert deny_unless(lambda:True)()

def test_not_policy():
    assert not_policy(lambda:False)() and not not_policy(lambda:None)()

def test_named_policies():
    assert tuple(named_policies({'read':lambda:True}))==('read',)

def test_evaluate_policies():
    assert evaluate_policies({'read':lambda:True,'write':lambda:False})=={'read':True,'write':False}

def test_require_named():
    assert require_named({'read':lambda:True},['read'])()

def test_require_any_named():
    assert require_any_named({'read':lambda:True,'write':lambda:False},['read','write'])()

def test_policy_decision():
    assert policy_decision({'read':lambda:False})=={'allowed':False,'denied':('read',)}

def test_conditional_policy():
    assert not conditional_policy(lambda:False,lambda:True)()

def test_observed_policy():
    assert observed_policy(lambda:True,lambda v:None)()

def test_policy_dependency():
    assert policy_dependency(lambda r:True)(None)
