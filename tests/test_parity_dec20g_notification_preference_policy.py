from pyweb.notification_preference_policy import NotificationPreferences

def test_preference_updates():
    original=NotificationPreferences({"mail"})
    changed=original.with_channel("sms",True).with_topic("news",True)
    assert changed.allows("sms","orders")
    assert not changed.allows("mail","news")
    assert not original.allows("sms","orders")
