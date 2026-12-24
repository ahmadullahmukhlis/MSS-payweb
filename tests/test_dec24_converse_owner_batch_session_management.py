import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.queue import Queue
from pyweb.converse_web_sessions import WebConversations,WebConversation,ConversationConflict,web_chat_router

@pytest.fixture
def service(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"chat.db"))
    WebConversation.__table__.create(db.engine)
    svc=WebConversations(Queue(db),"reply")
    a,b,c=svc.create("owner"),svc.create("owner"),svc.create("other")
    yield svc,a,b,c
    db.engine.dispose()

def test_inventory_never_exposes_other_owner_or_history(service):
    svc,a,b,c=service
    rows=svc.inventory("owner",[b,c,a])
    assert list(rows)==[b,c,a]
    assert rows[c] is None
    assert rows[a]=={"id":a,"revision":0,"pending":False}

def test_conflict_rolls_back_every_deletion(service):
    svc,a,b,c=service
    with pytest.raises(ConversationConflict):svc.delete_batch("owner",{a:0,b:1})
    assert svc.get("owner",a).revision==0
    with pytest.raises(ConversationConflict):svc.delete_batch("owner",{a:0,c:0})
    assert svc.get("owner",a).revision==0
    assert svc.delete_batch("owner",{a:0,b:0})==2
    assert svc.inventory("owner",[a,b])=={a:None,b:None}
    assert svc.get("other",c).revision==0

def test_invalid_selection(service):
    svc,a,b,c=service
    with pytest.raises(ValueError):svc.inventory("owner",[a,a])
    with pytest.raises(ValueError):svc.delete_batch("owner",{a:True})

def test_api_mutations_require_policy(service):
    svc,a,b,c=service
    app=FastAPI()
    app.include_router(web_chat_router(svc,lambda:1,lambda u:"owner",lambda u:True,lambda r,u:False))
    with TestClient(app) as client:
        r=client.post("/converse/web/sessions/inventory",json={"identities":[a,c]})
        assert r.status_code==200 and r.json()[c] is None
        assert r.headers["cache-control"]=="private, no-store"
        assert client.post("/converse/web/sessions/delete-batch",json={"revisions":{a:0}}).status_code==403
    assert svc.get("owner",a).revision==0
