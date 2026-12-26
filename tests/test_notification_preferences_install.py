from types import SimpleNamespace,ModuleType
import sys
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.database_notification_preferences import NotificationPreferenceRow
from pyweb.notification_preference_policy import NotificationPreferences
from pyweb.notification_preferences_install import PreferencesSettings,install_preferences_from_env
from pyweb.starter_account_services import AccountServices,installed_capabilities

def test_persistent_preference_install(tmp_path,monkeypatch):
    db=Database("sqlite:///"+str(tmp_path/"preferences.db"))
    try:
        NotificationPreferenceRow.__table__.create(db.engine)
        auth=SimpleNamespace(db=db,current_user=lambda:{"id":1})
        app=FastAPI()
        assert install_preferences_from_env(app,auth,environ={}) is None
        module=ModuleType("preference_install_callbacks")
        module.recipient=lambda user:str(user["id"])
        module.authorize=lambda user,recipient,action:True
        module.policy=lambda user,recipient:NotificationPreferences(["database","mail"])
        monkeypatch.setitem(sys.modules,module.__name__,module)
        env={"PYWEB_NOTIFICATION_PREFERENCES":"true","PYWEB_NOTIFICATION_PREFERENCES_RECIPIENT":module.__name__+":recipient","PYWEB_NOTIFICATION_PREFERENCES_AUTHORIZE":module.__name__+":authorize","PYWEB_NOTIFICATION_PREFERENCES_POLICY":module.__name__+":policy","PYWEB_NOTIFICATION_CHANNELS":"database,mail","PYWEB_NOTIFICATION_TOPICS":"news","PYWEB_NOTIFICATION_DEFAULT_CHANNELS":"database"}
        store=install_preferences_from_env(app,auth,environ=env)
        assert install_preferences_from_env(app,auth,environ=env) is store
        assert installed_capabilities(app)["notification_preferences"]
        c=TestClient(app);p="/api/account/notification-preferences"
        snapshot=c.get(p).json()
        assert snapshot["preferences"]["enabled"]==["database"]
        result=c.post(p+"/update",json={"channels":{"mail":True},"expected":snapshot["version"],"confirmed":True})
        assert result.status_code==200,result.text
        assert store.load("1").enabled==frozenset(["database","mail"])
        with pytest.raises(ValueError):install_preferences_from_env(app,auth,environ={**env,"PYWEB_NOTIFICATION_TOPICS":"alerts"})
        with pytest.raises(ValueError):PreferencesSettings.from_env({**env,"PYWEB_NOTIFICATION_DEFAULT_CHANNELS":"unknown"})
        assert AccountServices.from_env(env).notification_preferences
    finally:db.dispose()
