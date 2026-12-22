from pyweb import notification_quiet_hours as m
from datetime import datetime,time,timedelta,timezone
import pytest
now=datetime(2026,1,1,23,tzinfo=timezone.utc)
p={'a':m.QuietHours(time(22),time(7),'UTC'),'b':m.QuietHours(time(23),time(8),'UTC')}

def test_quiet_common_available():
    assert not m.quiet_common_available(p,now)

def test_quiet_common_next():
    assert m.quiet_common_next(p,now).hour==8

def test_quiet_common_plan():
    assert m.quiet_common_plan(p,now)['state']=='deferred'

def test_quiet_common_dispatch():
    assert m.quiet_common_dispatch(p,now,lambda:0,lambda v:v.hour)==8

def test_quiet_common_require():
    assert m.quiet_common_require(p,now.replace(hour=12)).hour==12

def test_quiet_policy_digest():
    assert len(m.quiet_policy_digest(p))==64

def test_quiet_policy_verify():
    assert m.quiet_policy_verify(p,m.quiet_policy_digest(p))==p

def test_quiet_policy_changes():
    assert m.quiet_policy_changes(p,{'a':p['a']})['removed']==('b',)

def test_quiet_common_report():
    assert m.quiet_common_report(p,now)['quiet']==('a','b')

def test_quiet_common_delay():
    assert m.quiet_common_delay(p,now)==32400

