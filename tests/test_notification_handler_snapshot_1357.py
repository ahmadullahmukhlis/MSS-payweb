from pyweb.advanced import Notifications

def test_notification_dispatch_uses_preflighted_handlers():
    notifications=Notifications()
    def first(recipient,message):
        notifications.unregister("second")
        return "first"
    notifications.register("first",first)
    notifications.register("second",lambda recipient,message:"second")
    assert notifications.send(["first","second"],"user","hello")=={"first":"first","second":"second"}
    assert notifications.available_channels()==("first",)
