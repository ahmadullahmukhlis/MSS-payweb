"""Telegram private-chat ingress for a trusted, authorized agent integration."""
import hmac
import asyncio
import math
import re
from fastapi import APIRouter, Request, HTTPException, Response
from starlette.concurrency import run_in_threadpool
from .persistent_webhook_inbox import inbox_consume_atomic
from .http_json_body_strict import json_content_type, decode_strict_json
from .http_request_size_limit import read_checked_body
from .orm_tools import sync_call

def telegram_router(queue, *, secret, bot_name, job_name, resolve_principal,
                    max_bytes=65536, max_messages=1024, timeout=10):
    if not isinstance(secret, str) or not re.fullmatch(r"[A-Za-z0-9_-]{32,256}", secret):
        raise ValueError("Strong webhook secret required")
    if not isinstance(bot_name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", bot_name):
        raise ValueError("Invalid bot name")
    if job_name not in queue.handlers or not callable(resolve_principal):
        raise ValueError("Configured handler and principal resolver required")
    if (type(max_bytes) is not int or not 1<=max_bytes<=262144
            or type(max_messages) is not int or not 1<=max_messages<=100000
            or type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=60):
        raise ValueError("Invalid webhook limits")
    router = APIRouter()
    private={"Cache-Control":"private, no-store"}

    def enqueue(payload):
        message = payload.get("message")
        if not isinstance(message, dict):
            return
        chat = message.get("chat")
        sender = message.get("from")
        if not isinstance(chat, dict) or not isinstance(sender, dict) or chat.get("type") != "private":
            return
        chat_id = chat.get("id")
        text = message.get("text")
        if (type(chat_id) is not int or not 0<chat_id<2**63 or type(sender.get("id")) is not int or sender.get("id") != chat_id
                or sender.get("is_bot") is not False or not isinstance(text, str)
                or not text.strip() or len(text.encode("utf-8")) > 4000):
            return
        principal = sync_call(resolve_principal,chat_id)
        if principal is None:
            return
        event_id = payload.get("update_id")
        if type(event_id) is not int or not 0<=event_id<2**63:
            raise ValueError("Invalid update ID")
        with queue.db.transaction() as session:
            inbox_consume_atomic(session, "telegram:" + bot_name, str(event_id), payload,
                    lambda s, _: queue.dispatch(job_name, {"chat_id": chat_id, "text": text,
                        "update_id": event_id}, session=s))

    @router.post("/converse/telegram", status_code=204)
    async def webhook(request: Request):
        values = request.headers.getlist("X-Telegram-Bot-Api-Secret-Token")
        if len(values)!=1 or not hmac.compare_digest(values[0].encode("utf-8"),secret.encode("ascii")):
            raise HTTPException(403,"Webhook authentication failed",headers=private)
        if request.headers.getlist("content-encoding") not in ([],["identity"]):
            raise HTTPException(415,"Unsupported encoding",headers=private)
        try:
            json_content_type(request)
            async with asyncio.timeout(timeout):
                body=await read_checked_body(request.scope,request.receive,max_bytes=max_bytes,
                                             max_messages=max_messages)
            if body is None:
                raise ValueError("Disconnected")
            payload=decode_strict_json(body,max_bytes=max_bytes)
            if not isinstance(payload,dict):
                raise ValueError("Invalid update")
            await run_in_threadpool(enqueue,payload)
        except TimeoutError:
            raise HTTPException(408,"Webhook intake timed out",headers=private) from None
        except OverflowError:
            raise HTTPException(413,"Webhook exceeds budget",headers=private) from None
        except HTTPException as exc:
            raise HTTPException(exc.status_code,exc.detail,headers=private) from None
        except (ValueError,UnicodeError,RecursionError):
            raise HTTPException(400,"Invalid update",headers=private) from None
        return Response(status_code=204,headers=private)
    return router

def agent_reply_handler(registry, resolve_principal, send):
    """Recheck authorization at delivery time; send must be a trusted adapter."""
    def handle(payload):
        if not isinstance(payload,dict) or set(payload)!={"chat_id","text","update_id"}:
            raise ValueError("Invalid reply payload")
        chat,text,event=payload["chat_id"],payload["text"],payload["update_id"]
        if type(chat) is not int or chat<=0 or type(event) is not int or event<0 or not isinstance(text,str) or not text.strip() or len(text.encode("utf-8"))>4000:
            raise ValueError("Invalid reply payload")
        principal = sync_call(resolve_principal,chat)
        if principal is None:
            return
        answer = sync_call(registry.run,principal,text)
        if not isinstance(answer, str) or not answer.strip() or len(answer.encode("utf-8")) > 4096:
            raise ValueError("Reply exceeds messaging limits")
        sync_call(send,chat,answer)
    return handle
