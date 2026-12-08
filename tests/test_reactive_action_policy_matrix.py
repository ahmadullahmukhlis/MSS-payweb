from pyweb.reactive_action_policy_matrix import ActionPolicy
def test_policy():
    policy=ActionPolicy({("Counter","reset"):["admin"]},lambda u:u["roles"])
    assert policy({"roles":["admin"]},"Counter","reset")
    assert not policy({"roles":["reader"]},"Counter","reset")
    assert not policy({"roles":["admin"]},"Counter","unknown")
