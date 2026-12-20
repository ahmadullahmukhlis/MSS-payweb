import pytest
from pyweb import broadcast_channel_pattern_policy as m
def policy():
    p=m.ChannelPolicy();p.register("orders.{id}",lambda user,id:id=="1");return p

def test_validate_channel():
    with pytest.raises(ValueError):m.validate_channel("a..b")

def test_validate_pattern():
    with pytest.raises(ValueError):m.validate_pattern("a.{x}.{x}")

def test_matching_rules():
    assert m.matching_rules(policy(),"orders.1")==((0,{"id":"1"}),)

def test_match_report():
    assert m.match_report(policy(),"orders.1")["matched"]

def test_register_checked():
    with pytest.raises(ValueError):m.register_checked(policy(),"orders.{id}",lambda *a,**k:True)

def test_compile_policy():
    assert m.compile_policy([("a",lambda user:True)])(1,"a")

def test_authorize_channel():
    assert not m.authorize_channel(policy(),1,"orders.2")

def test_require_channel():
    with pytest.raises(PermissionError):m.require_channel(policy(),1,"orders.2")

def test_ambiguous_channels():
    p=policy();p.register("orders.1",lambda u:True);assert m.ambiguous_channels(p,["orders.1"])==("orders.1",)

def test_require_unambiguous():
    assert m.require_unambiguous(policy(),["orders.1"])
