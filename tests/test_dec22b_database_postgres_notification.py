import pytest
from types import SimpleNamespace as N
from pyweb.database_postgres_notification import *
R={"created":"events"};E=[{"event":"created","payload":1}]
def test_registry():assert pg_event_registry(R)==R
def test_entry():assert pg_event_entry(R,"created",1)[0]=="events"
def test_plan():assert len(pg_event_plan(R,E))==1
def test_bytes():assert pg_event_plan_bytes(pg_event_plan(R,E))>0
def test_report():assert pg_event_plan_report(pg_event_plan(R,E))["channels"]=={"events":1}
def test_dispatch(monkeypatch):
    import pyweb.database_postgres_notification as m
    monkeypatch.setattr(m,"notify_batch",lambda s,p,**k:len(p))
    assert pg_event_dispatch(None,R,E)==1
def test_authorized():
    with pytest.raises(PermissionError):pg_event_authorized(None,R,E,actor=None,authorize=lambda *_:True)
def test_changes():assert pg_event_route_changes(R,{"created":"new"})["changed"]==("created",)
def test_decode():assert pg_event_decode_routed(R,"events",notification_encode(pg_event_plan(R,E)[0][1]))["payload"]==1
def test_consume():assert pg_event_consume(R,"events",notification_encode(pg_event_plan(R,E)[0][1]),{("created",1):lambda v:v+1})==2
