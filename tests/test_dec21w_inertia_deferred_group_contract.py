import pytest
from pyweb.inertia_deferred_group_contract import *
def groups():return {"g":{"a":lambda:1,"b":lambda:2}}
def policy():return deferred_policy(groups(),{"a":lambda p:p=="admin","b":lambda p:False})
def test_policy():
    with pytest.raises(ValueError):deferred_policy(groups(),{})
def test_allowed():assert deferred_allowed(policy(),"admin","a")
def test_names():assert deferred_authorized_names(policy(),"admin")==("a",)
def test_groups():assert set(deferred_authorized_groups(policy(),"admin")["g"])=={"a"}
def test_selection():
    with pytest.raises(PermissionError):deferred_authorized_selection(policy(),"admin",["a","b"])
def test_resolve():assert deferred_authorized_resolve(policy(),"admin",["a"])=={"a":1}
def test_budget():
    with pytest.raises(ValueError):deferred_budgeted_loader(lambda:"large",1)()
def test_group_budget():assert deferred_budgeted_groups(groups(),{"a":10,"b":10})["g"]["a"]()==1
def test_provider():
    p=deferred_authorized_provider(groups(),{"a":lambda _:True,"b":lambda _:False},lambda _:1,limits={"a":10,"b":10})
    assert set(p(None))=={"a"}
def test_report():assert deferred_authorization_report(policy(),"admin")["denied"]==("b",)
