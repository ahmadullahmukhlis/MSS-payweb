"""Explicit GitHub issue-comment ingress for trusted application integrations.

The app must resolve stable GitHub account IDs to authorized local principals.
No GitHub commands or replies are sent by this module itself.
"""
import asyncio
import hashlib
import hmac
import re

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from .http_json_body_strict import decode_strict_json, read_json_bytes
from .persistent_webhook_inbox import inbox_consume_atomic
from .queue import Queue
from .orm_tools import sync_call


def _id(value):
    return type(value) is int and 1 <= value < 2**63


def _text(value):
    return isinstance(value,str) and bool(value.strip()) and len(value.encode("utf-8"))<=4000


def _job(payload, installation, repository, prefix):
    if not isinstance(payload,dict):
        raise ValueError("Invalid event")
    if payload.get("action")!="created":
        return None
    install=payload.get("installation")
    repo=payload.get("repository")
    if not isinstance(install,dict) or not _id(install.get("id")) or install["id"]!=installation:
        raise PermissionError("Unexpected installation")
    if not isinstance(repo,dict) or not _id(repo.get("id")) or repo["id"]!=repository:
        raise PermissionError("Unexpected repository")
    issue,comment,sender=(payload.get(k) for k in ("issue","comment","sender"))
    if not all(isinstance(v,dict) for v in (issue,comment,sender)):
        raise ValueError("Invalid comment event")
    if "pull_request" in issue:
        return None
    user=comment.get("user")
    if not isinstance(user,dict) or user.get("type")!="User" or sender.get("type")!="User":
        return None
    if not _id(user.get("id")) or not _id(sender.get("id")) or user["id"]!=sender["id"]:
        raise ValueError("Invalid sender")
    if not _id(issue.get("number")) or not _id(comment.get("id")):
        raise ValueError("Invalid comment identity")
    body=comment.get("body")
    if not isinstance(body,str) or not body.startswith(prefix+" "):
        return None
    text=body[len(prefix)+1:].strip()
    if not _text(text):
        return None
    return {"installation_id":installation,"repository_id":repository,
            "issue_number":issue["number"],"comment_id":comment["id"],
            "user_id":user["id"],"text":text}


def github_router(queue,*,secret,installation_id,repository_id,job_name,
                  resolve_principal,prefix="/ask"):
    if (not isinstance(queue,Queue) or job_name not in queue.handlers
            or not callable(resolve_principal)):
        raise ValueError("Registered job and identity resolver required")
    if type(secret) is not bytes or not 32<=len(secret)<=256:
        raise ValueError("Webhook secret required")
    if not _id(installation_id) or not _id(repository_id):
        raise ValueError("Explicit installation and repository required")
    if not isinstance(prefix,str) or not re.fullmatch(r"/[a-z][a-z0-9-]{0,31}",prefix):
        raise ValueError("Invalid command prefix")
    router=APIRouter()
    headers={"Cache-Control":"private, no-store"}

    def enqueue(payload):
        job=_job(payload,installation_id,repository_id,prefix)
        if job is None:
            return
        if sync_call(resolve_principal,repository_id,job["user_id"],job["issue_number"]) is None:
            return
        # The comment identity is signed in the body, unlike delivery headers.
        source=f"github:{installation_id}:{repository_id}"
        with queue.db.transaction() as session:
            inbox_consume_atomic(session,source,str(job["comment_id"]),job,
                   lambda s,p:queue.dispatch(job_name,p,session=s))

    @router.post("/converse/github",status_code=204)
    async def webhook(request:Request):
        signatures=request.headers.getlist("X-Hub-Signature-256")
        if len(signatures)!=1 or not re.fullmatch(r"sha256=[a-f0-9]{64}",signatures[0]):
            raise HTTPException(403,"Webhook authentication failed",headers=headers)
        if request.headers.getlist("content-encoding") not in ([],["identity"]):
            raise HTTPException(415,"Unsupported encoding",headers=headers)
        try:
            async with asyncio.timeout(10):
                raw=await read_json_bytes(request,max_bytes=262144)
        except TimeoutError:
            raise HTTPException(408,"Webhook timed out",headers=headers) from None
        expected="sha256="+hmac.new(secret,raw,hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected,signatures[0]):
            raise HTTPException(403,"Webhook authentication failed",headers=headers)
        if request.headers.getlist("X-GitHub-Event")!=["issue_comment"]:
            return Response(status_code=204,headers=headers)
        try:
            await run_in_threadpool(enqueue,decode_strict_json(raw,max_bytes=262144))
        except PermissionError:
            raise HTTPException(403,"Webhook denied",headers=headers) from None
        except (ValueError,UnicodeError):
            raise HTTPException(400,"Invalid comment event",headers=headers) from None
        return Response(status_code=204,headers=headers)
    return router


def github_reply_handler(registry,resolve_principal,send,*,installation_id,repository_id):
    if not _id(installation_id) or not _id(repository_id) or not callable(resolve_principal) or not callable(send):
        raise ValueError("Explicit trusted reply policy required")
    def handle(payload):
        if (not isinstance(payload,dict) or set(payload)!={"installation_id","repository_id","issue_number","comment_id","user_id","text"}
                or any(not _id(payload[k]) for k in ("installation_id","repository_id","issue_number","comment_id","user_id"))
                or payload["installation_id"]!=installation_id or payload["repository_id"]!=repository_id
                or not _text(payload["text"])):
            raise ValueError("Invalid reply job")
        principal=sync_call(resolve_principal,repository_id,payload["user_id"],payload["issue_number"])
        if principal is None:
            return
        answer=sync_call(registry.run,principal,payload["text"])
        if not _text(answer):
            raise ValueError("Invalid reply")
        # The injected sender must implement destination policy and idempotency.
        return sync_call(send,repository_id,payload["issue_number"],answer,payload["comment_id"])
    return handle
