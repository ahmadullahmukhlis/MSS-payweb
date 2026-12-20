import pytest
from pyweb import billing_subscription_owned_listing as m
from types import SimpleNamespace
from contextlib import nullcontext
def db(rows):
    return SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(scalars=lambda q:iter(rows))))
def row(identity="sub_a",status="active"):return SimpleNamespace(id=identity,status=status,event_time=10)

def test_validate_page():
    with pytest.raises(ValueError):m.validate_page("cus_a","",True)

def test_validate_statuses():
    with pytest.raises(ValueError):m.validate_statuses(["unknown"])

def test_subscription_record():
    assert m.subscription_record(row())["id"]=="sub_a"

def test_owned_page():
    assert m.owned_page(db([row(),row("sub_b")]),"cus_a",limit=1)["next_cursor"]=="sub_a"

def test_authorized_page():
    with pytest.raises(PermissionError):m.authorized_page(None,"cus_a",actor=1,authorize=lambda *a:False)

def test_collect_pages():
    assert m.collect_pages(db([row()]),"cus_a",actor=1,authorize=lambda *a:True)["next_cursor"] is None

def test_status_counts():
    assert m.status_counts([{"status":"active"}])=={"active":1}

def test_inventory_report():
    assert m.inventory_report({"items":[],"next_cursor":None})["complete"]

def test_require_complete():
    with pytest.raises(ValueError):m.require_complete({"next_cursor":"sub_a"})

def test_filtered_subscription_router():
    a=SimpleNamespace(current_user=lambda:{"id":1},db=db([row()]));assert len(m.filtered_subscription_router(a,lambda u:"cus_a").routes)==1
