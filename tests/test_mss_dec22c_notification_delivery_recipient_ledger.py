from pyweb import notification_delivery_summary as m
import pytest
rows={'u1':[m.ChannelResult('mail','accepted')],'u2':[m.ChannelResult('mail','failed')]}

def test_recipient_delivery_inventory():
    assert m.recipient_delivery_inventory(rows)['u1']==tuple(rows['u1'])

def test_recipient_delivery_report():
    assert m.recipient_delivery_report(rows)['u2']['summary']['failed']==1

def test_recipient_delivery_summary():
    assert m.recipient_delivery_summary(rows)['complete']==1

def test_recipient_delivery_retry_plan():
    assert m.recipient_delivery_retry_plan(rows)=={'u2':('mail',)}

def test_recipient_delivery_merge():
    assert m.recipient_delivery_merge(rows,{'u2':[m.ChannelResult('mail','accepted')]})['u2'][0].status=='accepted'

def test_recipient_delivery_require_complete():
    assert m.recipient_delivery_require_complete({'u1':rows['u1']})['complete']==1

def test_recipient_delivery_documents():
    assert m.recipient_delivery_documents(rows)['u2'][0]['status']=='failed'

def test_recipient_delivery_restore():
    assert m.recipient_delivery_restore(m.recipient_delivery_documents(rows))==m.recipient_delivery_inventory(rows)

def test_recipient_delivery_recovered():
    assert m.recipient_delivery_recovered(rows,{'u2':[m.ChannelResult('mail','accepted')]})==('u2',)

def test_recipient_delivery_require_channels():
    assert m.recipient_delivery_require_channels(rows,{'u1':['mail']})=={'u1':True}

