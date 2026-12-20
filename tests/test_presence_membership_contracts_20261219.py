import pytest
from pyweb import broadcast_shared_presence as m
from unittest.mock import Mock
def presence():
    p=Mock();p.authorize=lambda *a:True;p.members.return_value=["a","b"];return p

def test_validate_membership():
    with pytest.raises(ValueError):m.validate_membership("a","b","c",True)

def test_require_membership_access():
    with pytest.raises(PermissionError):m.require_membership_access(presence(),None,"a","b")

def test_join_checked():
    p=presence();m.join_checked(p,1,"a","b","c");p.join.assert_called_once_with(1,"a","b","c",ttl=60)

def test_renew_checked():
    p=presence();p.renew.return_value=False;assert m.renew_checked(p,1,"a","b","c") is False

def test_leave_checked():
    p=presence();m.leave_checked(p,1,"a","b","c");p.leave.assert_called_once_with("a","b","c")

def test_member_page():
    assert m.member_page(presence(),1,"a","b",limit=1)=={"members":("a",),"truncated":True}

def test_member_report():
    assert m.member_report({"members":("a",),"truncated":False})["count"]==1

def test_require_complete_page():
    with pytest.raises(RuntimeError):m.require_complete_page({"members":[],"truncated":True})

def test_member_changes():
    assert m.member_changes({"members":["a"],"truncated":False},{"members":["b"],"truncated":False})["left"]==("a",)

def test_prune_authorized():
    p=presence();p.prune.return_value=2;assert m.prune_authorized(p,actor=1,authorize=lambda *a:True,confirmed=True)==2
