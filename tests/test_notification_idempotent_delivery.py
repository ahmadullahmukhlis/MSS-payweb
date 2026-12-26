from datetime import datetime,timezone,timedelta
import pytest
from pyweb.database import Database
from pyweb.database_notifications import NotificationContent
from pyweb.notification_read_state import InboxReadRow
from pyweb.notification_idempotent_delivery import IdempotentDatabaseNotifications,NotificationIdentityConflict

def test_retained_idempotent_notification_delivery(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"once.db"))
    try:
        InboxReadRow.__table__.create(db.engine);NotificationContent.__table__.create(db.engine)
        service=IdempotentDatabaseNotifications(db)
        now=datetime(2026,1,1,tzinfo=timezone.utc)
        assert service.send_once("1","a","orders",{"x":1,"y":2},created=now)["status"]=="created"
        service.read_state.mark_read("1","a",now)
        result=service.send_once("1","a","orders",{"y":2,"x":1},created=now+timedelta(days=1))
        assert result["status"]=="existing"
        row=service.get("1","a")
        assert row["created"]==int(now.timestamp()) and row["read_at"]==int(now.timestamp())
        with pytest.raises(NotificationIdentityConflict):
            service.send_once("1","a","orders",{"x":2})
        with pytest.raises(NotificationIdentityConflict):
            service.send_once("1","a","other",{"x":1,"y":2})
        with pytest.raises(NotificationIdentityConflict):
            service.send_many_once([("1","0","orders",{}),("1","a","orders",{})])
        assert service.get("1","0") is None
        assert service.send_once("2","a","orders",{})["status"]=="created"
        with pytest.raises(ValueError):service.send_many_once([("1","b","orders",{}),("1","b","orders",{})])
        service.read_state.create("1","legacy",now)
        with pytest.raises(NotificationIdentityConflict):service.send_once("1","legacy","orders",{})
        rows=service.send_many_once([("2","z","orders",{}),("1","a","orders",{"x":1,"y":2})])
        assert [v["status"] for v in rows]==["created","existing"]
    finally:db.dispose()
