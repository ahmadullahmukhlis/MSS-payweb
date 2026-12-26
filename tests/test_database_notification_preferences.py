import pytest
from pyweb.database import Database
from pyweb.notification_preference_policy import NotificationPreferences,preference_digest
from pyweb.database_notification_preferences import DatabaseNotificationPreferences,NotificationPreferenceRow

def test_persistent_preference_cas(tmp_path):
    url="sqlite:///"+str(tmp_path/"preferences.db")
    db=Database(url)
    try:
        NotificationPreferenceRow.__table__.create(db.engine)
        default=NotificationPreferences(["database"])
        store=DatabaseNotificationPreferences(db,default=default)
        initial=preference_digest(default)
        changed=NotificationPreferences(["database","mail"],["news"])
        assert store.load("1")==default
        assert store.save("1",initial,changed.as_dict())
        assert not store.save("1",initial,default.as_dict())
        assert store.load("2")==default
        db2=Database(url)
        try:
            another=DatabaseNotificationPreferences(db2,default=default)
            assert another.load("1")==changed
            assert another.reset("1",preference_digest(changed))
            assert store.load("1")==default
            assert not store.delete("1",preference_digest(changed))
            assert store.delete("1",initial)
        finally:db2.dispose()
        with pytest.raises(ValueError):store.save("1","bad",default.as_dict())
        with pytest.raises(ValueError):store.load("")
        with pytest.raises(ValueError):store.save("1",initial,{"enabled":["bad name"],"muted_topics":[]})
    finally:db.dispose()
