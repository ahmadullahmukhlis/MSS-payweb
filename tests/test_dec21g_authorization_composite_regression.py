from pyweb.security_authorization_policy_composition import strict_policy, threshold_policy, denial_overrides, policy_for_subject, policy_map, policy_report, require_policy_result, policy_with_context, policy_assertion, strict_policy_dependency

def test_strict_policy():
    assert not strict_policy(lambda:1)()


def test_threshold_policy():
    assert threshold_policy(2,lambda:True,lambda:True,lambda:False)()


def test_denial_overrides():
    assert not denial_overrides(lambda:True,lambda:True)()


def test_policy_for_subject():
    assert policy_for_subject(1,lambda s,x:s==x)(1)


def test_policy_map():
    assert policy_map({'read':lambda x:True},lambda x:x)('read')


def test_policy_report():
    assert policy_report({'a':lambda:True,'b':lambda:False})['denied']==('b',)


def test_require_policy_result():
    assert require_policy_result(lambda:True)


def test_policy_with_context():
    assert policy_with_context(lambda c:c['ok'],{'ok':True})()


def test_policy_assertion():
    assert policy_assertion(lambda:False,False) is False


def test_strict_policy_dependency():
    assert callable(strict_policy_dependency(lambda request:True))
