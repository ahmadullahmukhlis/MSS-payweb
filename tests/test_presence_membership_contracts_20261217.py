import pytest
from pyweb import broadcast_shared_presence as m
from unittest.mock import patch
from types import SimpleNamespace
from contextlib import nullcontext
def presence():return m.Presence(None,lambda u,c,s:u==s,clock=lambda:100)

def test_validate_membership():
    with pytest.raises(ValueError):presence().validate_membership("a","b","c",301)

def test_require_authorized():
    with pytest.raises(PermissionError):presence().require_authorized("a","room","b")

def test_leave_authorized():
    p=presence()
    with patch.object(p,"leave",return_value=True):assert p.leave_authorized("a","room","conn","a")

def test_member_page():
    p=presence();p.db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(scalars=lambda q:["a","b"])))
    assert p.member_page("a","room","a",limit=1)=={"members":["a"],"next_after":"a"}

def test_iter_member_pages():
    p=presence()
    with patch.object(p,"member_page",side_effect=[{"members":["a"],"next_after":"a"},{"members":["b"],"next_after":None}]):assert len(list(p.iter_member_pages("a","room","a")))==2

def test_collect_members():
    p=presence()
    with patch.object(p,"iter_member_pages",return_value=iter([{"members":["a"],"next_after":None}])):assert p.collect_members("a","room","a")["members"]==["a"]

def test_member_report():
    p=presence()
    with patch.object(p,"collect_members",return_value={"members":["a"],"next_after":None}):assert p.member_report("a","room","a")["complete"]

def test_connection_status():
    p=presence();p.db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(scalar=lambda q:120)))
    assert p.connection_status("a","room","conn","a")["remaining"]==20

def test_require_live_connection():
    p=presence()
    with patch.object(p,"connection_status",return_value=None),pytest.raises(LookupError):p.require_live_connection("a","room","conn","a")

def test_renew_or_expired():
    p=presence()
    with patch.object(p,"renew",return_value=False),pytest.raises(LookupError):p.renew_or_expired("a","room","conn","a")
