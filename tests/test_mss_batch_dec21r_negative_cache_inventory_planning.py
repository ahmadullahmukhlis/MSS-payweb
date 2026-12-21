from pyweb import cache_negative_entry_policy as m
from datetime import datetime,timedelta,timezone
import pytest
t=datetime(2026,1,1,tzinfo=timezone.utc)
a=m.NegativeEntry.create('not_found',t,timedelta(seconds=20))
b=m.NegativeEntry.create('empty_result',t-timedelta(seconds=20),timedelta(seconds=10))
rows={'a':a,'b':b}

def test_negative_state():
    assert m.negative_state(a,t)=='active'

def test_negative_ttl_inventory():
    assert m.negative_ttl_inventory(rows,t)=={'a':20,'b':0}

def test_negative_active_inventory():
    assert m.negative_active_inventory(rows,t)=={'a':a}

def test_negative_select_reason():
    assert m.negative_select_reason(rows,'empty_result')=={'b':b}

def test_negative_next_expiry():
    assert m.negative_next_expiry(rows,t)==a.expires_at

def test_negative_inventory_report():
    assert m.negative_inventory_report(rows,t)['expired']==('b',)

def test_negative_cap_inventory():
    assert m.negative_cap_inventory(rows,t)['a'].expires_at==t

def test_negative_expiring_keys():
    assert m.negative_expiring_keys(rows,t,timedelta(seconds=20))==('a',)

def test_negative_inventory_document():
    assert m.negative_inventory_document(rows)['a']==a.as_dict()

def test_negative_inventory_from_document():
    assert m.negative_inventory_from_document(m.negative_inventory_document(rows))==rows
