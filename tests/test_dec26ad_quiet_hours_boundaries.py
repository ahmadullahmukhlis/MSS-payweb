from datetime import datetime,time,timedelta,timezone
from zoneinfo import ZoneInfo
import pytest
from pyweb.notification_quiet_hours import (QuietHours,quiet_common_next,quiet_common_plan,
    quiet_weekday_policy,quiet_weekday_next,quiet_weekday_plan,quiet_delivery_deadline)

UTC=timezone.utc
def test_exact_end():
    q=QuietHours(time(22),time(6,0,10,123), "UTC")
    now=datetime(2026,1,1,23,0,45,tzinfo=UTC)
    assert q.next_available(now)==datetime(2026,1,2,6,0,10,123,tzinfo=UTC)
def test_subminute_gap():
    q=QuietHours(time(6,0,20),time(6,0,10),"UTC")
    assert q.next_available(datetime(2026,1,1,6,0,30,tzinfo=UTC))==datetime(2026,1,2,6,0,10,tzinfo=UTC)
def test_spring_forward():
    q=QuietHours(time(0),time(2,30),"America/New_York")
    now=datetime(2026,3,8,6,59,45,tzinfo=UTC)
    assert q.next_available(now)==datetime(2026,3,8,7,tzinfo=UTC)
def test_fall_back_first_fold():
    q=QuietHours(time(0),time(1,30),"America/New_York")
    assert q.next_available(datetime(2026,11,1,5,15,15,tzinfo=UTC))==datetime(2026,11,1,5,30,tzinfo=UTC)
def test_fall_back_second_fold():
    q=QuietHours(time(0),time(1,30),"America/New_York")
    assert q.next_available(datetime(2026,11,1,6,15,15,tzinfo=UTC))==datetime(2026,11,1,6,30,tzinfo=UTC)
def test_common_exact():
    rows={"a":QuietHours(time(22),time(6,0,1),"UTC"),"b":QuietHours(time(22),time(6,0,2),"UTC")}
    assert quiet_common_next(rows,datetime(2026,1,1,23,0,45,tzinfo=UTC))==datetime(2026,1,2,6,0,2,tzinfo=UTC)
def test_common_budget():
    rows={"a":QuietHours(time(22),time(6),"UTC")}
    assert quiet_common_next(rows,datetime(2026,1,1,23,tzinfo=UTC),maximum_minutes=1) is None
def test_weekday_exact():
    p=quiet_weekday_policy({0:QuietHours(time(22),time(6,0,5),"UTC")},"UTC")
    assert quiet_weekday_next(p,datetime(2026,1,5,23,0,25,tzinfo=UTC))==datetime(2026,1,6,6,0,5,tzinfo=UTC)
def test_deadline_fold():
    zone=ZoneInfo("America/New_York")
    now=datetime(2026,11,1,1,45,tzinfo=zone,fold=0)
    deadline=datetime(2026,11,1,1,15,tzinfo=zone,fold=1)
    p=quiet_weekday_policy({},"America/New_York")
    assert quiet_weekday_plan(p,now,deadline=deadline)["state"]=="ready"
    assert quiet_common_plan({},now,deadline=deadline)["state"]=="ready"
def test_deadline_exclusive():
    q=QuietHours(time(22),time(6,0,1),"UTC")
    now=datetime(2026,1,1,23,0,5,tzinfo=UTC)
    assert quiet_delivery_deadline(q,now,datetime(2026,1,2,6,0,1,tzinfo=UTC)) is None
