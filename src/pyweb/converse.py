"""Telegram private-chat ingress for a trusted, authorized agent integration."""
import hmac
import json
import re
from fastapi import APIRouter, Request, HTTPException
from starlette.concurrency import run_in_threadpool
from .persistent_webhook_inbox import consume

def telegram_router(queue, *, secret, bot_name, job_name, resolve_principal):
    if not isinstance(secret, str) or not re.fullmatch(r"[A-Za-z0-9_-]{32,256}", secret):
        raise ValueError("Strong webhook secret required")
    if not isinstance(bot_name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", bot_name):
        raise ValueError("Invalid bot name")
    if job_name not in queue.handlers or not callable(resolve_principal):
        raise ValueError("Configured handler and principal resolver required")
    router = APIRouter()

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
        if (type(chat_id) is not int or chat_id <= 0 or sender.get("id") != chat_id
                or sender.get("is_bot") is not False or not isinstance(text, str)
                or not text.strip() or len(text.encode("utf-8")) > 4000):
            return
        principal = resolve_principal(chat_id)
        if principal is None:
            return
        event_id = payload.get("update_id")
        if type(event_id) is not int or event_id < 0:
            raise ValueError("Invalid update ID")
        with queue.db.transaction() as session:
            consume(session, "telegram:" + bot_name, str(event_id), payload,
                    lambda s, _: queue.dispatch(job_name, {"chat_id": chat_id, "text": text,
                        "update_id": event_id}, session=s))

    @router.post("/converse/telegram", status_code=204)
    async def webhook(request: Request):
        values = request.headers.getlist("X-Telegram-Bot-Api-Secret-Token")
        if len(values) != 1 or not hmac.compare_digest(values[0].encode("utf-8"), secret.encode("ascii")):
            raise HTTPException(403, "Webhook authentication failed")
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 65536:
                raise HTTPException(413, "Webhook too large")
        try:
            payload = json.loads(body)
            if not isinstance(payload, dict):
                raise ValueError("Invalid update")
            await run_in_threadpool(enqueue, payload)
        except (ValueError, UnicodeError, RecursionError):
            raise HTTPException(400, "Invalid update") from None
    return router

def agent_reply_handler(registry, resolve_principal, send):
    """Recheck authorization at delivery time; send must be a trusted adapter."""
    def handle(payload):
        if not isinstance(payload,dict) or set(payload)!={"chat_id","text","update_id"}:
            raise ValueError("Invalid reply payload")
        chat,text,event=payload["chat_id"],payload["text"],payload["update_id"]
        if type(chat) is not int or chat<=0 or type(event) is not int or event<0 or not isinstance(text,str) or not text.strip() or len(text.encode("utf-8"))>4000:
            raise ValueError("Invalid reply payload")
        principal = resolve_principal(chat)
        if principal is None:
            return
        answer = registry.run(principal, text)
        if not isinstance(answer, str) or not answer.strip() or len(answer.encode("utf-8")) > 4096:
            raise ValueError("Reply exceeds messaging limits")
        send(chat, answer)
    return handle
