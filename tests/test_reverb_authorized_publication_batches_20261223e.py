import pytest
from unittest.mock import Mock
from pyweb import reverb_publish_policy as m
@pytest.fixture
def p():
    transport=Mock(spec=m.RedisBroadcast)
    transport.publish.side_effect=lambda channel,payload:channel
    return m.ChannelPublisher(transport,lambda user,channel,event:channel!='blocked')

def test_publication_payload(p):
    assert m.publication_payload('orders','Created',{'id':1})=={'event':'Created','data':{'id':1}}

def test_publication_size(p):
    assert m.publication_size('orders','Created',{})>0

def test_publication_batch(p):
    with pytest.raises(ValueError):m.publication_batch([('orders','Created',{})],max_bytes=1)

def test_publication_channels(p):
    assert m.publication_channels([('orders','Created',{}),('orders','Updated',{})])==('orders',)

def test_publication_authorize(p):
    with pytest.raises(PermissionError):m.publication_authorize(p,1,[('blocked','Created',{})])

def test_publish_batch(p):
    assert m.publish_batch(p,1,[('orders','Created',{})])==('orders',)

def test_publish_channels(p):
    assert m.publish_channels(p,1,['orders','users'],'Created',{})==('orders','users')

def test_publication_plan_report(p):
    assert m.publication_plan_report([('orders','Created',{})])['count']==1

def test_publish_batch_report(p):
    assert m.publish_batch_report(p,1,[('orders','Created',{})])['published']==1

def test_publication_require_channel_budget(p):
    with pytest.raises(ValueError):m.publication_require_channel_budget([('orders','Created',{}),('users','Created',{})],1)
