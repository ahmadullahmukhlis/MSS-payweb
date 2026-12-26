from datetime import datetime,timezone,timedelta
import pytest
from pyweb.database import Database
from pyweb.database_notifications import DatabaseNotifications,NotificationContent
from pyweb.notification_read_state import InboxReadRow
from pyweb.notification_content_retention import preview_read_retention,prune_read_retention

def test_read_retention_exact_selection(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"retention.db"))
    try:
        InboxReadRow.__table__.create(db.engine);NotificationContent.__table__.create(db.engine)
        service=DatabaseNotifications(db);store=service.read_state
        now=datetime.now(timezone.utc).replace(microsecond=0);old=now-timedelta(days=30)
        service.send_many([("1","a","orders",{}),("1","b","orders",{}),("1","c","orders",{}),("2","a","orders",{})],created=old)
        for recipient,key in (("1","a"),("1","b"),("2","a")):assert store.mark_read(recipient,key,old)
        store.create("1","legacy",old);store.mark_read("1","legacy",old)
        policy=lambda actor,recipient,action:actor==1 and recipient=="1"
        opts={"actor":1,"authorize":policy,"limit":1}
        preview=preview_read_retention(store,"1",now,**opts)
        assert preview["selected"]==1 and preview["more"]
        with pytest.raises(PermissionError):prune_read_retention(store,"1",now,expected=preview["version"],**opts)
        store.mark_unread("1","a")
        with pytest.raises(LookupError):prune_read_retention(store,"1",now,expected=preview["version"],confirmed=True,**opts)
        preview=preview_read_retention(store,"1",now,**opts)
        assert prune_read_retention(store,"1",now,expected=preview["version"],confirmed=True,**opts)["removed"]==1
        assert service.get("1","b") is None
        assert service.get("1","a") is not None and service.get("1","c") is not None
        assert service.get("2","a") is not None and store.get("1","legacy") is not None
        with pytest.raises(PermissionError):preview_read_retention(store,"2",now,**opts)
    finally:db.dispose()
