from datetime import datetime,timedelta,timezone
from pyweb.cache_expiry_window import ExpiryWindow

from pyweb.cache_expiry_window import expiry_from_deadlines, expiry_age, expiry_refresh_at, expiry_refresh_due, expiry_ttl_seconds, expiry_extend_stale, expiry_cap, expiry_inventory, expiry_refresh_candidates, expiry_read_or_refresh

def test_expiry_from_deadlines():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExpiryWindow(a,s,s)
    assert expiry_from_deadlines(a,a+s,a+2*s)==w


def test_expiry_age():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExpiryWindow(a,s,s)
    assert expiry_age(w,a+s)==s


def test_expiry_refresh_at():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExpiryWindow(a,s,s)
    assert expiry_refresh_at(w,lead=s)==a


def test_expiry_refresh_due():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExpiryWindow(a,s,s)
    assert expiry_refresh_due(w,a+s)


def test_expiry_ttl_seconds():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExpiryWindow(a,s,s)
    assert expiry_ttl_seconds(w,a)==120


def test_expiry_extend_stale():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExpiryWindow(a,s,s)
    assert expiry_extend_stale(w,s).expires_at==a+3*s


def test_expiry_cap():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExpiryWindow(a,s,s)
    assert expiry_cap(w,a+s).stale==timedelta(0)


def test_expiry_inventory():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExpiryWindow(a,s,s)
    assert expiry_inventory({'x':w},a+s)=={'x':'stale'}


def test_expiry_refresh_candidates():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExpiryWindow(a,s,s)
    assert expiry_refresh_candidates({'x':w},a+s)==('x',)


def test_expiry_read_or_refresh():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExpiryWindow(a,s,s)
    assert expiry_read_or_refresh(w,a+2*s,1,lambda:2)==2
