import pytest
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace as N
from zoneinfo import ZoneInfo
from pyweb.cron import *
T=datetime(2026,1,1,tzinfo=timezone.utc)
def scheduler():return N(tasks={k:Task(k,Cron("*/5 * * * *"),ZoneInfo("UTC"),lambda:None,None,None) for k in ("a","b")})
def test_aware():
    with pytest.raises(ValueError):cron_aware(datetime(2026,1,1))
def test_budget():
    with pytest.raises(ValueError):cron_scan_budget(0)
def test_occurrences():assert cron_occurrences("*/5 * * * *","UTC",T,minutes=10)==(T+timedelta(minutes=5),T+timedelta(minutes=10))
def test_next():assert cron_next_occurrence("0 2 * * *","UTC",T)==T+timedelta(hours=2)
def test_task():assert len(cron_task_forecast(scheduler(),"a",T,minutes=5))==1
def test_fleet():assert len(cron_fleet_forecast(scheduler(),T,minutes=5))==2
def test_collision():assert cron_collision_report(scheduler(),T,minutes=5)=={T+timedelta(minutes=5):("a","b")}
def test_window():assert len(cron_due_in_window(scheduler(),T,T+timedelta(minutes=5)))==2
def test_document():assert cron_forecast_document(scheduler(),T,minutes=5)[0]["name"]=="a"
def test_auth():
    with pytest.raises(PermissionError):cron_authorized_forecast(scheduler(),T,actor=None,authorize=lambda *_:True)
