import pytest
from pyweb import reverb_subscribe_policy as m
from unittest.mock import Mock
@pytest.fixture
def sub():
    raw=Mock();raw.receive.side_effect=[{'id':'1','payload':1},{'id':'2','payload':2},None]
    return m.AuthorizedSubscription(raw,1,'events',lambda *a:True)

def test_subscription_channels(sub):
    assert m.subscription_channels(['one','two'])==('one','two')

def test_require_subscription_channels(sub):
    with pytest.raises(PermissionError):m.require_subscription_channels(1,['one'],lambda *a:False)

def test_subscription_budget(sub):
    with pytest.raises(ValueError):m.subscription_budget(maximum=0)

def test_receive_batch(sub):
    assert len(m.receive_batch(sub))==2

def test_receive_payloads(sub):
    assert m.receive_payloads(sub)==(1,2)

def test_receive_matching(sub):
    assert m.receive_matching(sub,lambda event:event['payload']==2)[0]['id']=='2'

def test_receive_each(sub):
    seen=[];assert m.receive_each(sub,seen.append)==2 and len(seen)==2

def test_subscribe_channels(sub):
    with pytest.raises(PermissionError):m.subscribe_channels(None,1,['one'],lambda *a:False)

def test_receive_channel_batches(sub):
    assert len(m.receive_channel_batches({'events':sub})['events'])==2

def test_receive_channel_payloads(sub):
    assert m.receive_channel_payloads({'events':sub})=={'events':(1,2)}
