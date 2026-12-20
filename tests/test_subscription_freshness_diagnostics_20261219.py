import pytest
from pyweb import billing_subscription_freshness_gate as m
from types import SimpleNamespace
from contextlib import nullcontext
def db(rows):
    return SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(execute=lambda q:iter(rows))))

def test_validate_freshness():
    with pytest.raises(ValueError):m.validate_freshness("c",["cancelled"],300,1000)

def test_event_age():
    assert m.event_age(100,120)==20

def test_event_is_fresh():
    assert not m.event_is_fresh(101,100,30)

def test_entitlement_rows():
    assert m.entitlement_rows(db([("s","active",90)]),"c",now=100)["items"][0]["id"]=="s"

def test_freshness_report():
    assert m.freshness_report({"items":[{"event_time":90}],"now":100,"truncated":False})["oldest_age"]==10

def test_authorized_entitlement_report():
    with pytest.raises(PermissionError):m.authorized_entitlement_report(None,"c",actor="u",authorize=lambda *a:False)

def test_strict_entitlement():
    from unittest.mock import patch
    with patch.object(m,"fresh_entitlement",return_value=True):assert m.strict_entitlement(None,"c",now=100)

def test_require_entitlement():
    from unittest.mock import patch
    with patch.object(m,"strict_entitlement",return_value=False),pytest.raises(PermissionError):m.require_entitlement(None,"c")

def test_remaining_freshness():
    assert m.remaining_freshness(90,100,30)==20

def test_entitlement_dependency():
    from unittest.mock import patch
    with patch.object(m,"strict_entitlement",return_value=True):assert m.entitlement_dependency(None,lambda u:"c",lambda:1)(1)==1
