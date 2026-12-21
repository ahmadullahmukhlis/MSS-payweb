from datetime import datetime,time,timedelta,timezone
from pyweb.notification_quiet_hours import QuietHours
from pyweb.notification_quiet_hours import quiet_hours_document, quiet_hours_from_document, quiet_duration, quiet_hours_delay, quiet_delivery_deadline, quiet_delivery_plan, quiet_hours_batch, quiet_hours_with_zone, quiet_hours_filter, deliver_outside_quiet_hours

def test_quiet_hours_document():
    q=QuietHours(time(22),time(6),'UTC')
    now=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert quiet_hours_document(q)['start']=='22:00:00'


def test_quiet_hours_from_document():
    q=QuietHours(time(22),time(6),'UTC')
    now=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert quiet_hours_from_document(quiet_hours_document(q))==q


def test_quiet_duration():
    q=QuietHours(time(22),time(6),'UTC')
    now=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert quiet_duration(q)==28800


def test_quiet_hours_delay():
    q=QuietHours(time(22),time(6),'UTC')
    now=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert quiet_hours_delay(q,now)==7*3600


def test_quiet_delivery_deadline():
    q=QuietHours(time(22),time(6),'UTC')
    now=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert quiet_delivery_deadline(q,now,now+timedelta(hours=1)) is None


def test_quiet_delivery_plan():
    q=QuietHours(time(22),time(6),'UTC')
    now=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert quiet_delivery_plan(q,now)['state']=='deferred'


def test_quiet_hours_batch():
    q=QuietHours(time(22),time(6),'UTC')
    now=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert len(quiet_hours_batch(q,[now]))==1


def test_quiet_hours_with_zone():
    q=QuietHours(time(22),time(6),'UTC')
    now=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert quiet_hours_with_zone(q,'Asia/Kabul').timezone=='Asia/Kabul'


def test_quiet_hours_filter():
    q=QuietHours(time(22),time(6),'UTC')
    now=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert quiet_hours_filter(q,[now,now+timedelta(hours=8)])==(now,)


def test_deliver_outside_quiet_hours():
    q=QuietHours(time(22),time(6),'UTC')
    now=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert deliver_outside_quiet_hours(q,now,lambda:'sent',defer=lambda v:'deferred')=='deferred'
