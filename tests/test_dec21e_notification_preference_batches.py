from pyweb.notification_preference_policy import NotificationPreferences

def test_channels():
    p=NotificationPreferences({'mail','sms'},{'marketing'})
    assert p.channels()==('mail','sms')

def test_topics():
    p=NotificationPreferences({'mail','sms'},{'marketing'})
    assert p.topics()==('marketing',)

def test_channel_enabled():
    p=NotificationPreferences({'mail','sms'},{'marketing'})
    assert p.channel_enabled('mail')

def test_topic_muted():
    p=NotificationPreferences({'mail','sms'},{'marketing'})
    assert p.topic_muted('marketing')

def test_with_channels():
    p=NotificationPreferences({'mail','sms'},{'marketing'})
    assert p.with_channels({'sms':False,'push':True}).channels()==('mail','push')

def test_with_topics():
    p=NotificationPreferences({'mail','sms'},{'marketing'})
    assert p.with_topics({'marketing':False,'news':True}).topics()==('news',)

def test_decision():
    p=NotificationPreferences({'mail','sms'},{'marketing'})
    assert p.decision('mail','marketing')['reason']=='topic_muted'

def test_select_report():
    p=NotificationPreferences({'mail','sms'},{'marketing'})
    assert p.select_report(['mail','push'],'orders')['push']['allowed'] is False

def test_restrict():
    p=NotificationPreferences({'mail','sms'},{'marketing'})
    assert p.restrict(NotificationPreferences({'mail'},{'news'})).channels()==('mail',)

def test_as_dict():
    p=NotificationPreferences({'mail','sms'},{'marketing'})
    assert p.as_dict()=={'enabled':['mail','sms'],'muted_topics':['marketing']}
