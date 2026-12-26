import pytest
from pyweb.database import Database
from pyweb.database_notifications import DatabaseNotifications,NotificationContent
from pyweb.notification_read_state import InboxReadRow
from pyweb.notification_preference_policy import NotificationPreferences
from pyweb.notification_database_delivery import PreferredDatabaseDelivery

def test_preferred_database_delivery(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"delivery.db"))
    try:
        InboxReadRow.__table__.create(db.engine);NotificationContent.__table__.create(db.engine)
        service=DatabaseNotifications(db)
        preferences={"1":NotificationPreferences(["database"],["news"]),"2":NotificationPreferences([])}
        calls=[]
        def load(recipient):calls.append(recipient);return preferences[recipient]
        delivery=PreferredDatabaseDelivery(service,preferences_for=load,policy_for=lambda a,r:NotificationPreferences(["database"],["blocked"]),authorize=lambda actor,r,t:actor=="system" and r in preferences)
        entries=[("1","a","orders",{"title":"Ready"}),("1","b","news",{}),("1","c","blocked",{}),("2","a","orders",{})]
        plan=delivery.preview(entries,actor="system")
        assert plan["selected"]==[{"recipient":"1","notification_id":"a"}]
        assert [r["reason"] for r in plan["suppressed"]]==["topic_muted","policy_denied","channel_disabled"]
        assert calls==["1","2"] and service.get("1","a") is None
        result=delivery.send(entries,actor="system")
        assert result["delivered"]==plan["selected"] and service.get("1","a")["payload"]["title"]=="Ready"
        assert service.get("1","b") is None and service.get("2","a") is None
        calls.clear()
        with pytest.raises(PermissionError):delivery.send([("1","new","orders",{}),("3","x","orders",{})],actor="system")
        assert not calls and service.get("1","new") is None
        with pytest.raises(ValueError):delivery.send([entries[0],entries[0]],actor="system")
    finally:db.dispose()
