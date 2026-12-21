from datetime import datetime,timedelta,timezone
from pyweb.notification_expiration_policy import NotificationExpiry

from pyweb.notification_expiration_policy import expiry_delivery_at, expiry_retry_at, expiry_batch_states, expiry_batch_active, expiry_batch_purge, expiry_delivery_order, expiry_earliest_deadline, expiry_limit_batch, expiry_delivery_report, expiry_dispatch

def test_expiry_delivery_at():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NotificationExpiry(a,2*s)
    assert expiry_delivery_at(e,a-s)==a


def test_expiry_retry_at():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NotificationExpiry(a,2*s)
    assert expiry_retry_at(e,a,2*s) is None


def test_expiry_batch_states():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NotificationExpiry(a,2*s)
    assert expiry_batch_states({'x':e},a)=={'x':'active'}


def test_expiry_batch_active():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NotificationExpiry(a,2*s)
    assert expiry_batch_active({'x':e},a)==('x',)


def test_expiry_batch_purge():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NotificationExpiry(a,2*s)
    assert expiry_batch_purge({'x':e},a+2*s)==('x',)


def test_expiry_delivery_order():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NotificationExpiry(a,2*s)
    assert expiry_delivery_order({'x':e},a)==('x',)


def test_expiry_earliest_deadline():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NotificationExpiry(a,2*s)
    assert expiry_earliest_deadline({'x':e},a)==a+2*s


def test_expiry_limit_batch():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NotificationExpiry(a,2*s)
    assert expiry_limit_batch({'x':e},a+s)['x'].ttl==s


def test_expiry_delivery_report():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NotificationExpiry(a,2*s)
    assert expiry_delivery_report({'x':e},a)=={'active':1}


def test_expiry_dispatch():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NotificationExpiry(a,2*s)
    assert expiry_dispatch(e,a,lambda:1,lambda v:2)==1
