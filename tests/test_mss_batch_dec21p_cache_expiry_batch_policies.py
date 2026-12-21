from pyweb import cache_expiry_window as m
from datetime import datetime,timedelta,timezone
import pytest
t=datetime(2026,1,1,tzinfo=timezone.utc)
d=lambda n:timedelta(seconds=n)
w=m.ExpiryWindow(t,d(10),d(5))
rows={'fresh':w,'expired':m.ExpiryWindow(t-d(20),d(10),d(5))}

def test_expiry_total_lifetime():
    assert m.expiry_total_lifetime(w)==d(15)

def test_expiry_staleness():
    assert m.expiry_staleness(w,t+d(12))==d(2)

def test_expiry_renew_many():
    assert m.expiry_renew_many(rows,t)['expired'].created==t

def test_expiry_state_counts():
    assert m.expiry_state_counts(rows,t)=={'fresh':1,'stale':0,'expired':1}

def test_expiry_select_state():
    assert m.expiry_select_state(rows,t,'expired')==('expired',)

def test_expiry_earliest_deadline():
    assert m.expiry_earliest_deadline(rows,t)==t+d(15)

def test_expiry_cap_many():
    assert m.expiry_cap_many(rows,t+d(8))['fresh'].expires_at==t+d(8)

def test_expiry_ttl_inventory():
    assert m.expiry_ttl_inventory(rows,t)=={'fresh':15.0,'expired':0.0}

def test_expiry_can_serve():
    assert m.expiry_can_serve(w,t+d(12)) and not m.expiry_can_serve(w,t+d(12),allow_stale=False)

def test_expiry_read_inventory():
    assert m.expiry_read_inventory(rows,t)['expired']['refresh']
