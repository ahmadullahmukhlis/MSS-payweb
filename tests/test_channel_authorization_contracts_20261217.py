import pytest
from pyweb import broadcast_channel_pattern_policy as m
def policy():
    p=m.ChannelPolicy();p.register("user.{id}",lambda u,id:u==id);return p

def test_validate_pattern():
    with pytest.raises(ValueError):m.validate_pattern("x.{id}.{id}")

def test_pattern_parameters():
    assert m.pattern_parameters("user.{id}")==("id",)

def test_render_channel():
    assert m.render_channel("user.{id}",{"id":"a"})=="user.a"

def test_channel_parameters():
    assert m.channel_parameters("user.{id}","user.a")=={"id":"a"}

def test_rule_matches():
    assert m.rule_matches(policy(),"user.a")==(0,)

def test_channel_decision():
    assert m.channel_decision(policy(),"a","user.a")["allowed"]

def test_require_channel():
    with pytest.raises(PermissionError):m.require_channel(policy(),"b","user.a")

def test_authorize_channels():
    assert m.authorize_channels(policy(),"a",["user.a","user.b"])=={"user.a":True,"user.b":False}

def test_register_batch():
    p=policy()
    with pytest.raises(ValueError):m.register_batch(p,[("x",lambda u:True),("user.{id}",lambda u,id:True)])
    assert len(p.rules)==1

def test_policy_report():
    assert m.policy_report(policy(),["other"])["unmatched"]==("other",)
