from pyweb.advanced import Notifications

def test_channel_catalog_is_snapshot():
    notifications=Notifications()
    notifications.register("mail",lambda recipient,message:None)
    names=notifications.available_channels()
    notifications.register("sms",lambda recipient,message:None)
    assert names==("mail",)
    assert notifications.available_channels()==("mail","sms")
    notifications.unregister("mail")
    assert notifications.available_channels()==("sms",)
