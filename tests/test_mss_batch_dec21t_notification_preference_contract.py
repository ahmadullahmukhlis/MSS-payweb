from pyweb.notification_preference_policy import NotificationPreferences as P
import pytest
p=P({'email','sms'},{'promo'})

def test_from_dict():
    assert P.from_dict(p.as_dict())==p

def test_allowed_channels():
    assert p.allowed_channels(['email','push'],'order')==('email',)

def test_denied_channels():
    assert p.denied_channels(['email','push'],'order')==('push',)

def test_require_channel():
    assert p.require_channel('email','order')=='email'

def test_require_channels():
    assert p.require_channels(['email','sms'],'order')==('email','sms')

def test_channel_count():
    assert p.channel_count()==2

def test_muted_count():
    assert p.muted_count()==1

def test_changes():
    assert p.changes(p.with_channel('push',True))['enabled']==('push',)

def test_restrict_channels():
    assert p.restrict_channels(['email','push']).channels()==('email',)

def test_delivery_report():
    assert p.delivery_report(['email','push'],'order')=={'allowed':('email',),'denied':{'push':'channel_disabled'}}
