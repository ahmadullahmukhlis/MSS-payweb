import pytest
from datetime import timezone,timedelta
from pyweb.notification_quiet_hours import *
T=datetime(2026,1,5,23,tzinfo=timezone.utc)
P=quiet_weekday_policy({0:QuietHours(time(22),time(6),"UTC")},"UTC")
def test_policy():assert P["zone"]=="UTC"
def test_active():assert quiet_weekday_active(P,T+timedelta(hours=2))
def test_next():assert quiet_weekday_next(P,T)==T+timedelta(hours=7)
def test_plan():assert quiet_weekday_plan(P,T,deadline=T+timedelta(hours=1))["state"]=="expired"
def test_doc():assert "0" in quiet_weekday_document(P)["policies"]
def test_load():assert quiet_weekday_load(quiet_weekday_document(P))==P
def test_changes():assert quiet_weekday_changes(P,quiet_weekday_policy({},"UTC"))["days_changed"]==(0,)
def test_dispatch():assert quiet_weekday_dispatch(P,T,lambda:"sent",lambda v:"deferred")=="deferred"
def test_batch():assert quiet_weekday_batch({"u":P},T)["u"]["state"]=="deferred"
def test_report():assert quiet_weekday_report({"u":P},T)=={"deferred":1}
