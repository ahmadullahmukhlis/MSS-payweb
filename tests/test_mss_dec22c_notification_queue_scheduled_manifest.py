from pyweb import notification_queue_adapter as m
from unittest.mock import Mock
import pytest
def adapter():return m.NotificationJobs(Mock(),{'mail':lambda *v:True})
entry={'channel':'mail','delivery_id':'d1','recipient':'u','message':{'x':1}}
rows=[{**entry,'delay':10}]

def test_scheduled_delivery_plan():
    assert m.scheduled_delivery_plan(adapter(),rows)==tuple(rows)

def test_scheduled_delivery_manifest():
    assert m.scheduled_delivery_manifest(adapter(),rows)[0]['delay']==10

def test_scheduled_delivery_report():
    assert m.scheduled_delivery_report(adapter(),rows)['delays']=={10:1}

def test_scheduled_delivery_verify():
    assert m.scheduled_delivery_verify(adapter(),rows,m.scheduled_delivery_manifest(adapter(),rows))==tuple(rows)

def test_scheduled_delivery_authorize():
    assert m.scheduled_delivery_authorize(adapter(),rows,actor=1,authorize=lambda *v:True)==tuple(rows)

def test_scheduled_delivery_dispatch():
    assert len(m.scheduled_delivery_dispatch(adapter(),rows,session=Mock(),actor=1,authorize=lambda *v:True))==1

def test_scheduled_delivery_dispatch_verified():
    assert len(m.scheduled_delivery_dispatch_verified(adapter(),rows,m.scheduled_delivery_manifest(adapter(),rows),session=Mock(),actor=1,authorize=lambda *v:True))==1

def test_scheduled_delivery_delay_limit():
    assert m.scheduled_delivery_delay_limit(adapter(),rows,10)==tuple(rows)

def test_scheduled_delivery_groups():
    assert m.scheduled_delivery_groups(adapter(),rows)=={10:tuple(rows)}

def test_scheduled_delivery_select():
    assert m.scheduled_delivery_select(adapter(),rows,through=9)==()

