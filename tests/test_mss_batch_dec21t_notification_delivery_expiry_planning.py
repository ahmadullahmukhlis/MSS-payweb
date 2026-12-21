from pyweb import notification_expiration_policy as m
from datetime import datetime,timedelta,timezone
import pytest
t=datetime(2026,1,1,tzinfo=timezone.utc)
d=lambda n:timedelta(seconds=n)
rows={'a':m.NotificationExpiry(t,d(10)),'b':m.NotificationExpiry(t+d(5),d(10)),'c':m.NotificationExpiry(t-d(10),d(5))}

def test_expiry_batch_waiting():
    assert m.expiry_batch_waiting(rows,t)==('b',)

def test_expiry_remaining_inventory():
    assert m.expiry_remaining_inventory(rows,t)['a']==d(10)

def test_expiry_delivery_inventory():
    assert m.expiry_delivery_inventory(rows,t)=={'a':t,'b':t+d(5),'c':None}

def test_expiry_retry_inventory():
    assert m.expiry_retry_inventory(rows,t,d(10))['a'] is None

def test_expiry_expiring_within():
    assert m.expiry_expiring_within(rows,t,d(10))==('a',)

def test_expiry_require_active():
    assert m.expiry_require_active({'a':rows['a']},t)==('a',)

def test_expiry_inventory_document():
    assert m.expiry_inventory_document(rows)['a']==rows['a'].as_dict()

def test_expiry_inventory_from_document():
    assert m.expiry_inventory_from_document(m.expiry_inventory_document(rows))==rows

def test_expiry_dispatch_plan():
    assert m.expiry_dispatch_plan(rows,t)=={'send':('a',),'defer':{'b':t+d(5)},'drop':('c',)}

def test_expiry_latest_delivery():
    assert m.expiry_latest_delivery(rows['a'],d(10)) is None
