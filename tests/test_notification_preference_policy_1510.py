import pytest
from pyweb.notification_preference_policy import NotificationPreferences
def test_preferences():
    p=NotificationPreferences({"mail","sms"},{"marketing"})
    assert p.allows("mail","security")
    assert not p.allows("push","security")
    assert not p.allows("mail","marketing")
    assert p.select(["sms","mail","sms"],"security")==("sms","mail")
    with pytest.raises(ValueError): NotificationPreferences("mail")
