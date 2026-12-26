from types import SimpleNamespace
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb.notification_preference_policy import NotificationPreferences,preference_digest
from pyweb.notification_preferences_api import notification_preferences_router

def test_preference_preview_and_cas():
    rows={"1":NotificationPreferences(["mail","database"]),"2":NotificationPreferences(["database"])}
    def current(x_user:int=Header(1)):return {"id":x_user}
    def save(recipient,expected,value):
        if preference_digest(rows[recipient])!=expected:return False
        rows[recipient]=NotificationPreferences.from_dict(value);return True
    app=FastAPI()
    app.include_router(notification_preferences_router(SimpleNamespace(current_user=current),recipient_for=lambda u:str(u["id"]),
        load=rows.__getitem__,save=save,authorize=lambda u,r,a:u["id"] in (1,2),policy_for=lambda *_:NotificationPreferences(["database"],["required-mute"]),
        channels=["mail","database"],topics=["news","required-mute"]))
    c=TestClient(app);p="/account/notification-preferences"
    initial=c.get(p).json()
    assert initial["effective"]=={"enabled":["database"],"muted_topics":["required-mute"]}
    assert c.get(p,headers={"X-User":"3"}).status_code==403
    assert c.post(p+"/preview",json={"channels":{"mail":True}}).status_code==403
    assert c.post(p+"/preview",json={"topics":{"required-mute":False}}).status_code==403
    assert c.post(p+"/preview",json={"channels":{"unknown":True}}).status_code==422
    patch={"channels":{"mail":False},"topics":{"news":True}}
    preview=c.post(p+"/preview",json=patch).json()
    assert preview["before"]==initial["version"] and rows["1"].channel_enabled("mail")
    body={**patch,"expected":preview["before"],"confirmed":True}
    assert c.post(p+"/update",json={**body,"confirmed":False}).status_code==403
    result=c.post(p+"/update",json=body)
    assert result.status_code==200 and result.json()["version"]==preview["after"]
    assert c.post(p+"/update",json=body).status_code==409
    assert rows["2"]==NotificationPreferences(["database"])
    assert c.get(p).headers["cache-control"]=="private, no-store"
