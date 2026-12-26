from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.notification_preferences_api import notification_preferences_router
from pyweb.notification_preference_policy import NotificationPreferences

def test_preference_strict_admission_before_callbacks():
    calls=[]
    def current():calls.append("auth");return {"id":1}
    def load(r):calls.append("load");return NotificationPreferences(["database"])
    app=FastAPI()
    app.include_router(notification_preferences_router(SimpleNamespace(current_user=current),recipient_for=lambda u:"1",
        load=load,save=lambda *a:True,authorize=lambda *a:True,policy_for=lambda *a:NotificationPreferences(["database"]),channels=["database"],topics=["news"]))
    c=TestClient(app);p="/account/notification-preferences/preview";h={"Content-Type":"application/json"}
    for raw,status in [(b'{"channels":{"database":false,"database":true}}',400),
        (b'{"topics":{"news":true},"topics":{"news":false}}',400),
        (b'{"topics":{"news":1e999}}',400),
        (b'{"topics":',400),(b'[]',422),
        (b'{"padding":"'+b'x'*33000+b'"}',413)]:
        result=c.post(p,content=raw,headers=h)
        assert result.status_code==status,result.text
        assert result.headers["cache-control"]=="private, no-store"
    assert c.post(p,content=b'{}',headers={"Content-Type":"text/plain"}).status_code==415
    assert c.post(p,content=b'{}',headers={**h,"Content-Encoding":"gzip"}).status_code==415
    assert calls==[]
    assert c.post(p,json={"topics":{"news":"true"}}).status_code==422
    assert c.post(p,json={"topics":{"news":True}}).status_code==200
    assert "load" in calls
