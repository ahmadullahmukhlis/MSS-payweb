from pyweb.authorization_named_action_registry import *
def registry(): return NamedActions({"read":ActionPolicy((lambda u:True,)),"write":ActionPolicy((lambda u:False,))})

def test_actions():
    assert registry().actions()==("read","write")

def test_has_action():
    assert registry().has_action("read")

def test_permitted_actions():
    assert registry().permitted_actions("u")==("read",)

def test_denied_actions():
    assert registry().denied_actions("u")==("write",)

def test_require_all():
    assert registry().require_all(["read"],"u")==("read",)

def test_decision_report():
    assert registry().decision_report(["read","missing"],"u")=={"read":True,"missing":False}

def test_guard():
    assert registry().guard("read",lambda u:u)("u")=="u"

def test_catalog():
    assert registry().catalog()["read"]=={"allow":1,"deny":0,"mode":"all"}

def test_select_actions():
    assert registry().select_actions(["read"]).actions()==("read",)

def test_with_mandatory_deny():
    assert not registry().with_mandatory_deny("read",lambda u:True).permits("read","u")
