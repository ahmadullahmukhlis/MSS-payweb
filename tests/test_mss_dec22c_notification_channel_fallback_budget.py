from pyweb import notification_channel_routing as m
import pytest
channels={'mail':lambda r,v:False,'sms':lambda r,v:True}

def test_channel_fallback_policy():
    assert m.channel_fallback_policy(['mail','sms'],channels)['channels']==('mail','sms')

def test_channel_fallback_execute():
    assert m.channel_fallback_execute(channels,m.channel_fallback_policy(channels,channels),1,'hi',actor=1,authorize=lambda *v:True)[-1]['ok']

def test_channel_fallback_outcomes():
    assert len(m.channel_fallback_outcomes([{'channel':'mail','ok':False}]))==1

def test_channel_fallback_report():
    assert m.channel_fallback_report([{'channel':'sms','ok':True}])['channel']=='sms'

def test_channel_fallback_require():
    assert m.channel_fallback_require([{'channel':'sms','ok':True}])['delivered']

def test_channel_fallback_pending():
    assert m.channel_fallback_pending(m.channel_fallback_policy(channels,channels),[{'channel':'mail','ok':False}])==('sms',)

def test_channel_fallback_resume():
    assert m.channel_fallback_resume(channels,m.channel_fallback_policy(channels,channels),[{'channel':'mail','ok':False}],1,'hi',actor=1,authorize=lambda *v:True)[-1]['ok']

def test_channel_fallback_remaining():
    assert m.channel_fallback_remaining(m.channel_fallback_policy(channels,channels),[])==2

def test_channel_fallback_digest():
    assert len(m.channel_fallback_digest(m.channel_fallback_policy(channels,channels)))==64

def test_channel_fallback_verified():
    assert m.channel_fallback_verified(channels,m.channel_fallback_policy(channels,channels),m.channel_fallback_digest(m.channel_fallback_policy(channels,channels)),1,'hi',actor=1,authorize=lambda *v:True)[-1]['ok']

