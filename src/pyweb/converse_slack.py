"""Signed Slack Events API ingestion for one configured workspace and application."""
import hashlib
import hmac
import json
import re
import time
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from .persistent_webhook_inbox import consume
from .queue import Queue

def _id(value,prefix):
    return isinstance(value,str) and re.fullmatch(prefix+r"[A-Za-z0-9]{1,63}",value) is not None

def slack_router(queue, *, signing_secret, app_id, team_id, job_name, resolve_principal, clock=time.time):
    if not isinstance(queue,Queue) or job_name not in queue.handlers or not callable(resolve_principal):
        raise ValueError("Registered handler and trusted resolver required")
    if not isinstance(signing_secret,str) or not re.fullmatch(r"[!-~]{32,256}",signing_secret):
        raise ValueError("Slack signing secret required")
    if not _id(app_id,"A") or not _id(team_id,"T") or len("slack:"+app_id+":"+team_id)>100 or not callable(clock):
        raise ValueError("Explicit application and workspace required")
    router=APIRouter()

    def enqueue(payload):
        if payload.get("type")!="event_callback":return
        if payload.get("api_app_id")!=app_id or payload.get("team_id")!=team_id:
            raise PermissionError("Unexpected Slack installation")
        if payload.get("is_ext_shared_channel") is True:return
        event=payload.get("event")
        if not isinstance(event,dict) or event.get("type")!="message" or event.get("channel_type")!="im":
            return
        if event.get("subtype") or event.get("bot_id") or event.get("app_id") or event.get("hidden"):
            return
        if event.get("team",team_id)!=team_id or event.get("user_team",team_id)!=team_id:
            return
        user,channel,text=event.get("user"),event.get("channel"),event.get("text")
        identity=payload.get("event_id")
        if not _id(user,"[UW]") or not _id(channel,"D") or not _id(identity,"Ev"):
            raise ValueError("Invalid message identity")
        if not isinstance(text,str) or not text.strip() or len(text.encode("utf-8"))>4000:
            return
        if resolve_principal(team_id,user,channel) is None:return
        job={"team_id":team_id,"user_id":user,"channel_id":channel,"event_id":identity,"text":text}
        with queue.db.transaction() as session:
            consume(session,"slack:"+app_id+":"+team_id,identity,job,
                    lambda s,_:queue.dispatch(job_name,job,session=s))

    @router.post("/converse/slack")
    async def webhook(request:Request):
        stamps=request.headers.getlist("X-Slack-Request-Timestamp")
        signatures=request.headers.getlist("X-Slack-Signature")
        if len(stamps)!=1 or len(signatures)!=1 or not re.fullmatch(r"[0-9]{1,12}",stamps[0]) or not re.fullmatch(r"v0=[a-f0-9]{64}",signatures[0]):
            raise HTTPException(403,"Webhook authentication failed")
        if abs(clock()-int(stamps[0]))>300:
            raise HTTPException(403,"Webhook authentication failed")
        body=bytearray()
        async for chunk in request.stream():
            if len(body)+len(chunk)>65536:
                raise HTTPException(413,"Webhook too large")
            body.extend(chunk)
        expected="v0="+hmac.new(signing_secret.encode("ascii"),b"v0:"+stamps[0].encode("ascii")+b":"+body,hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected,signatures[0]):
            raise HTTPException(403,"Webhook authentication failed")
        try:
            payload=json.loads(body)
            if not isinstance(payload,dict):raise ValueError("Invalid event")
            if payload.get("type")=="url_verification":
                challenge=payload.get("challenge")
                if not isinstance(challenge,str) or not 1<=len(challenge)<=1024:
                    raise ValueError("Invalid challenge")
                return JSONResponse({"challenge":challenge},headers={"Cache-Control":"no-store"})
            await run_in_threadpool(enqueue,payload)
        except PermissionError:raise HTTPException(403,"Unexpected Slack installation") from None
        except (ValueError,UnicodeError,RecursionError):raise HTTPException(400,"Invalid event") from None
        return Response(status_code=200,headers={"Cache-Control":"no-store"})
    return router

def slack_reply_handler(registry,resolve_principal,send,*,team_id):
    if not _id(team_id,"T") or not callable(resolve_principal) or not callable(send):
        raise ValueError("Trusted workspace, resolver and sender required")
    def handle(payload):
        if not isinstance(payload,dict) or set(payload)!={"team_id","user_id","channel_id","event_id","text"}:
            raise ValueError("Invalid reply job")
        team,user,channel,event,text=(payload[k] for k in ("team_id","user_id","channel_id","event_id","text"))
        if team!=team_id or not _id(user,"[UW]") or not _id(channel,"D") or not _id(event,"Ev") or not isinstance(text,str) or not text.strip() or len(text.encode("utf-8"))>4000:
            raise ValueError("Invalid reply job")
        principal=resolve_principal(team,user,channel)
        if principal is None:return
        answer=registry.run(principal,text)
        if not isinstance(answer,str) or not answer.strip() or len(answer.encode("utf-8"))>4000:
            raise ValueError("Invalid reply")
        # A trusted sender should post plain text and use the event ID for deduplication.
        send(team,channel,answer,event)
    return handle
