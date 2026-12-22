from pyweb import broadcast_bounded_channel_retention as m
from unittest.mock import Mock,patch
import pytest
p={'channel':'orders','before':100,'ids':(1,2)}

def test_retention_preview_inventory():
    assert m.retention_preview_inventory([p])==(p,)

def test_retention_inventory_report():
    assert m.retention_inventory_report([p])['selected']==2

def test_retention_inventory_require_budget():
    assert m.retention_inventory_require_budget([p],2)==(p,)

def test_retention_inventory_digest():
    assert len(m.retention_inventory_digest([p]))==64

def test_retention_inventory_verify():
    assert m.retention_inventory_verify([p],m.retention_inventory_digest([p]))==(p,)

def test_retention_inventory_authorize():
    assert m.retention_inventory_authorize([p],actor=1,authorize=lambda *v:True)==(p,)

def test_retention_inventory_execute():
    assert _execute()['orders']['deleted']==2

def test_retention_inventory_changes():
    assert m.retention_inventory_changes([p],[{**p,'ids':(1,)}])['changed']==('orders',)

def test_retention_inventory_results():
    assert m.retention_inventory_results({'orders':{'selected':2,'deleted':2}})['deleted']==2

def test_retention_inventory_require_complete():
    assert m.retention_inventory_require_complete({'orders':{'selected':2,'deleted':2}})['channels']==1

def _execute():
    from contextlib import nullcontext
    from types import SimpleNamespace
    s=Mock();s.execute.return_value.rowcount=2
    bus=SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(s)))
    return m.retention_inventory_execute(bus,[p],m.retention_inventory_digest([p]),actor=1,authorize=lambda *v:True,confirmed=True,maximum=2)
