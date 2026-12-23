import pytest
from pyweb import notification_preference_policy as p
@pytest.fixture
def pref(): return p.NotificationPreferences(["email","sms"],["marketing"])

def test_preference_topic_decisions(pref):
    assert p.preference_topic_decisions(pref,'email',['security','marketing'])['marketing']['allowed'] is False

def test_preference_allowed_topics(pref):
    assert p.preference_allowed_topics(pref,'email',['security','marketing'])==('security',)

def test_preference_denied_topics(pref):
    assert p.preference_denied_topics(pref,'email',['security','marketing'])==('marketing',)

def test_preference_common_policy(pref):
    assert p.preference_common_policy([pref,p.NotificationPreferences(['email'],['news'])]).topics()==('marketing','news')

def test_preference_opt_out_all(pref):
    assert p.preference_opt_out_all(pref).channel_count()==0

def test_preference_mute_topics(pref):
    assert p.preference_mute_topics(pref,['news']).topic_muted('news')

def test_preference_dispatch_allowed(pref):
    assert p.preference_dispatch_allowed(pref,['email','push'],'security',lambda c:c)=={'email':'email'}

def test_preference_require_topic(pref):
    with pytest.raises(PermissionError): p.preference_require_topic(pref,'email',['marketing'])

def test_preference_channel_coverage(pref):
    assert p.preference_channel_coverage(pref,['email','push'])['unavailable']==('sms',)

def test_preference_dispatch_plan(pref):
    assert p.preference_dispatch_plan(pref,['security','marketing'],['email'])==(('security','email'),)
