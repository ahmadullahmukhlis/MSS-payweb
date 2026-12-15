import hashlib,hmac,json
from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.persistent_webhook_inbox import InboxEvent
from pyweb.converse_slack import slack_router,slack_reply_handler

SECRET="s"*32
NOW=1700000000

def post(client,data,stamp=NOW,valid=True):
    body=json.dumps(data).encode()
    signature="v0="+hmac.new(SECRET.encode(),f"v0:{stamp}:".encode()+body,hashlib.sha256).hexdigest()
    return client.post("/converse/slack",content=body,headers={"X-Slack-Request-Timestamp":str(stamp),"X-Slack-Signature":signature if valid else "v0="+"0"*64,"Content-Type":"application/json"})

def test_signed_events_deduplicate_and_reauthorize(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"slack.db"))
    for model in (Job,InboxEvent):model.__table__.create(db.engine)
    queue=Queue(db)
    allowed=[True]
    resolve=lambda team,user,channel:{"id":1} if allowed[0] and (team,user,channel)==("T1","U1","D1") else None
    sent=[]
    handler=slack_reply_handler(SimpleNamespace(run=lambda principal,text:"answer"),resolve,lambda *args:sent.append(args),team_id="T1")
    queue.register("slack",handler)
    app=FastAPI()
    app.include_router(slack_router(queue,signing_secret=SECRET,app_id="A1",team_id="T1",job_name="slack",resolve_principal=resolve,clock=lambda:NOW))
    event={"type":"event_callback","api_app_id":"A1","team_id":"T1","event_id":"Ev1","event":{"type":"message","channel_type":"im","channel":"D1","user":"U1","text":"hello"}}
    try:
        with TestClient(app) as c:
            assert post(c,event,valid=False).status_code==403
            assert post(c,event,stamp=NOW-301).status_code==403
            assert post(c,{"type":"url_verification","challenge":"hello"}).json()=={"challenge":"hello"}
            assert post(c,{**event,"team_id":"T2"}).status_code==403
            assert post(c,{**event,"event_id":"Ev2","event":{**event["event"],"bot_id":"B1"}}).status_code==200
            assert post(c,event).status_code==200
            assert post(c,event).status_code==200
            with db.transaction() as s:
                payload=json.loads(s.query(Job).one().payload)
            allowed[0]=False
            handler(payload)
            assert not sent
            allowed[0]=True
            handler(payload)
            assert sent==[("T1","D1","answer","Ev1")]
    finally:db.engine.dispose()
