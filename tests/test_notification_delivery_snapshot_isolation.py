from pyweb.database import Database
from pyweb.database_notifications import DatabaseNotifications,NotificationContent
from pyweb.notification_read_state import InboxReadRow
from pyweb.notification_preference_policy import NotificationPreferences
from pyweb.notification_database_delivery import PreferredDatabaseDelivery

def test_authorization_cannot_mutate_validated_delivery_payload(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"delivery.db"))
    try:
        InboxReadRow.__table__.create(db.engine);NotificationContent.__table__.create(db.engine)
        service=DatabaseNotifications(db)
        payload={"nested":{"value":"before"}}
        entries=[["1","a","orders",payload]]
        def authorize(*args):
            payload["nested"]["value"]="after"
            entries[0][0]="2"
            return True
        delivery=PreferredDatabaseDelivery(service,preferences_for=lambda r:NotificationPreferences(["database"]),policy_for=lambda a,r:NotificationPreferences(["database"]),authorize=authorize)
        result=delivery.send(entries,actor="system")
        assert result["delivered"]==[{"recipient":"1","notification_id":"a"}]
        assert service.get("1","a")["payload"]=={"nested":{"value":"before"}}
        assert service.get("2","a") is None
    finally:db.dispose()
