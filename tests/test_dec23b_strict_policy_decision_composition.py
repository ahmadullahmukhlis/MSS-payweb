from pyweb.authorization_policy_composition import *
import asyncio

def test_policy_exactly_one():
    assert policy_exactly_one(lambda u:True,lambda u:False)("u")

def test_policy_threshold():
    assert not policy_threshold(2,lambda u:True,lambda u:False)("u")

def test_policy_deny_overrides():
    assert not policy_deny_overrides(lambda u:True,[lambda u:None])("u")

def test_policy_resource_type():
    assert not policy_resource_type(dict,lambda u,r:True)("u",[])

def test_policy_membership():
    assert not policy_membership(lambda u:True,[1])("u")

def test_policy_async_decision():
    assert asyncio.run(policy_async_decision(lambda u:True,"u"))

def test_policy_async_all():
    assert not asyncio.run(policy_async_all([lambda u:True,lambda u:False],"u"))

def test_policy_async_any():
    assert asyncio.run(policy_async_any([lambda u:False,lambda u:True],"u"))

def test_policy_async_require():
    assert asyncio.run(policy_async_require(lambda u:True,"u"))=="u"

def test_policy_async_guard():
    assert asyncio.run(policy_async_guard(lambda u:True,lambda u:u)("u"))=="u"
