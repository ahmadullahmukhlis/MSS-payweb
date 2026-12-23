from pyweb.scheduler_local_time_resolution import *
from datetime import date,time,timedelta

def test_local_interval():
    assert local_interval(datetime(2026,1,1),datetime(2026,1,2),"UTC")[1].day==2

def test_local_interval_seconds():
    assert local_interval_seconds(datetime(2026,3,8),datetime(2026,3,9),"America/New_York")==82800

def test_local_daily_schedule():
    assert len(local_daily_schedule(date(2026,1,1),time(9),"UTC",2))==2

def test_local_weekly_schedule():
    assert len(local_weekly_schedule(date(2026,1,1),time(9),"UTC",[3],days=7))==1

def test_local_monthly_schedule():
    assert local_monthly_schedule(date(2024,1,31),time(9),"UTC",2)[1].day==29

def test_local_schedule_next():
    assert local_schedule_next([datetime(2026,1,2,tzinfo=timezone.utc)],datetime(2026,1,1,tzinfo=timezone.utc)).day==2

def test_local_schedule_between():
    assert local_schedule_between([datetime(2026,1,1,tzinfo=timezone.utc)],datetime(2026,1,1,tzinfo=timezone.utc),datetime(2026,1,2,tzinfo=timezone.utc))[0].day==1

def test_local_offset_seconds():
    assert local_offset_seconds(datetime(2026,1,1,tzinfo=timezone.utc),"Asia/Kabul")==16200

def test_local_schedule_transitions():
    assert len(local_schedule_transitions([datetime(2026,1,1,tzinfo=timezone.utc),datetime(2026,7,1,tzinfo=timezone.utc)],"America/New_York"))==1

def test_local_schedule_utc_dates():
    assert local_schedule_utc_dates([datetime(2026,1,1,tzinfo=timezone.utc)])==(date(2026,1,1),)
