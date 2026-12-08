from pyweb.authorization_policy_composition import PolicySet,owner_policy

def test_policies():
    owner=owner_policy(lambda resource:resource["owner"],lambda user:user)
    active=lambda user,resource:resource["active"]
    policy=PolicySet([owner,active])
    assert policy("a",{"owner":"a","active":True})
    assert not policy("a",{"owner":"a","active":False})
    assert not policy(None,{"owner":None,"active":True})
