import pytest
from pyweb import security_authorization_policy_composition as m

async def policy(*args):return True

@pytest.mark.parametrize("compose",[m.all_policies,m.any_policy,m.deny_unless,m.not_policy])
def test_sync_policy_rejects_awaitable(compose):
    with pytest.raises(TypeError):compose(policy)()

def test_fail_closed_does_not_continue_after_invalid_callback():
    def forbidden():pytest.fail("policy executed")
    assert m.all_policies(policy,forbidden,fail_closed=True)() is False
    assert m.any_policy(policy,forbidden,fail_closed=True)() is False

def test_named_selections_reject_unhashable_values():
    for fn in (m.require_named,m.require_any_named):
        with pytest.raises(ValueError):fn({"a":lambda:True},[[]])

def test_regular_callbacks_preserve_semantics():
    assert m.all_policies(lambda:True,lambda:True)()
    assert m.any_policy(lambda:False,lambda:True)()
    assert m.not_policy(lambda:False)()
    assert not m.not_policy(lambda:None)()
    assert m.deny_unless(lambda:True)()
    with pytest.raises(PermissionError):m.deny_unless(lambda:False)()
