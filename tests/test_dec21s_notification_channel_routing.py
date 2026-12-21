import pytest
from pyweb import notification_channel_routing as c
def yes(*a): return True
def no(*a): return False
R={"email":no,"sms":yes}
def test_names(): assert c.channel_names(R)==("email","sms")
def test_missing(): assert c.channel_missing(["push","sms"],R)==("push",)
def test_enabled(): assert c.channel_enabled(R,disabled=["email"])==("sms",)
def test_require():
    with pytest.raises(ValueError): c.channel_require(["email"],R,disabled=["email"])
def test_report(): assert c.channel_policy_report(["email"],R)["ready"]
def test_priority(): assert c.channel_priority(["email","sms"],R,["sms"])==("sms","email")
def test_replace(): assert c.channel_registry_replace(R,"email",yes)["email"] is yes
def test_plan(): assert c.channel_authorized_plan(["email","sms"],R,actor=1,recipient=2,authorize=yes,disabled=["email"])=={"selected":("sms",),"excluded":("email",)}
def test_first():
    assert c.channel_dispatch_first(["email","sms"],R,2,"hi",actor=1,authorize=yes)=="sms"
    with pytest.raises(PermissionError): c.channel_dispatch_first(["sms"],R,2,"hi",actor=1,authorize=no)
def test_registry(): assert c.channel_registry_report(R)=={"count":2,"names":("email","sms")}
