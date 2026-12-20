import pytest
from pyweb import billing_webhook_event_inventory as m
from unittest.mock import patch
def row(i="a",kind="paid"):return {"id":i,"kind":kind,"created":10}
def allow(*a):return True

def test_validate_page_options():
    with pytest.raises(ValueError):m.validate_page_options("",True,None)

def test_validate_page():
    with pytest.raises(ValueError):m.validate_page({"items":[row()],"next_cursor":"b"},"",1)

def test_authorized_page():
    with pytest.raises(PermissionError):m.authorized_page(None,actor="u",authorize=lambda *a:False)

def test_iter_event_pages():
    with patch.object(m,"authorized_page",return_value={"items":[row()],"next_cursor":None}):assert len(list(m.iter_event_pages(None,actor="u",authorize=allow)))==1

def test_collect_events():
    with patch.object(m,"iter_event_pages",return_value=iter([{"items":[row()],"next_cursor":None}])):assert m.collect_events(None)["items"]==[row()]

def test_event_kind_counts():
    assert m.event_kind_counts({"items":[row()]})=={"paid":1}

def test_event_ids():
    assert m.event_ids({"items":[row()]})==("a",)

def test_inventory_report():
    assert m.inventory_report({"items":[row()],"next_cursor":None})["complete"]

def test_require_complete_inventory():
    with pytest.raises(RuntimeError):m.require_complete_inventory({"next_cursor":"a"})

def test_authorized_inventory_report():
    with patch.object(m,"collect_events",return_value={"items":[row()],"next_cursor":None}):assert m.authorized_inventory_report(None)["count"]==1
