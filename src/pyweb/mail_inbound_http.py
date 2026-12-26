"""Signed MIME intake with transactional queue admission and deduplication."""
import asyncio
import re
import time
import math
from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from .http_request_size_limit import read_checked_body, validate_intake_timeout
from .mail_inbound_queue import InboundMailQueue
from .webhook_rotating_signature_keys import RotatingWebhookKeys, verify_rotation_header

_ID = re.compile(r"[A-Za-z0-9_.:@+-]{1,200}")
_PRIVATE = {"Cache-Control": "no-store"}


def signed_mail_body(source, delivery_id, raw):
    """Bind provider and delivery identifier into the authenticated bytes."""
    if any(not isinstance(v, str) or not _ID.fullmatch(v) for v in (source, delivery_id)):
        raise ValueError("Invalid delivery identity")
    if type(raw) is not bytes or not 1 <= len(raw) <= 16777216:
        raise ValueError("Invalid MIME body")
    return b"pyweb-inbound-mail-v1\0" + source.encode("ascii") + b"\0" + delivery_id.encode("ascii") + b"\0" + raw


def mail_signature_header(keys,key_id,source,delivery_id,raw,timestamp):
    from .webhook_rotating_signature_keys import rotation_signature_header
    body=signed_mail_body(source,delivery_id,raw)
    return rotation_signature_header(keys,key_id,body,timestamp,max_bytes=16777728)


def _header(request, name, maximum):
    values = request.headers.getlist(name)
    if len(values) != 1 or not 1 <= len(values[0]) <= maximum:
        raise HTTPException(400, "Invalid mail intake headers", headers=_PRIVATE)
    return values[0]


class SignedInboundMail:
    def __init__(self, service, source, keys, *, authorize, clock=time.time, timeout=15):
        if not isinstance(service, InboundMailQueue) or not isinstance(keys, RotatingWebhookKeys):
            raise TypeError("Expected inbound queue and rotating keys")
        if not isinstance(source, str) or not _ID.fullmatch(source) or not callable(authorize) or not callable(clock):
            raise ValueError("Invalid intake policy")
        self.service, self.source, self.keys = service, source, keys
        self.authorize, self.clock = authorize, clock
        self.timeout = validate_intake_timeout(timeout)

    def router(self, path="/mail/inbound"):
        if not isinstance(path, str) or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+", path):
            raise ValueError("Invalid intake path")
        router = APIRouter()

        @router.post(path, include_in_schema=False)
        async def intake(request: Request):
            delivery = _header(request, "x-delivery-id", 200)
            signature = _header(request, "x-webhook-signature", 2048)
            if not _ID.fullmatch(delivery) or _header(request, "content-type", 100) != "message/rfc822":
                raise HTTPException(400, "Invalid mail intake headers", headers=_PRIVATE)
            if request.headers.getlist("content-encoding") not in ([], ["identity"]):
                raise HTTPException(400, "Unsupported content encoding", headers=_PRIVATE)
            try:
                timer=asyncio.timeout(self.timeout)
                async with timer:
                    raw = await read_checked_body(request.scope, request.receive, max_bytes=self.service.max_bytes)
                if timer.expired():raise TimeoutError("Mail intake timed out")
            except TimeoutError:
                raise HTTPException(408, "Mail intake timed out", headers=_PRIVATE) from None
            except OverflowError:
                raise HTTPException(413, "Mail exceeds budget", headers=_PRIVATE) from None
            except ValueError:
                raise HTTPException(400, "Invalid mail framing", headers=_PRIVATE) from None
            if not raw:
                raise HTTPException(400, "Missing MIME body", headers=_PRIVATE)
            signed = signed_mail_body(self.source, delivery, raw)
            now=self.clock()
            if type(now) not in (int,float) or not math.isfinite(now) or not 0<=now<2**63:
                raise HTTPException(503,"Mail verification unavailable",headers=_PRIVATE)
            if not verify_rotation_header(self.keys, signed, signature, now=int(now),max_bytes=self.service.max_bytes+512):
                raise HTTPException(401, "Mail signature denied", headers=_PRIVATE)
            try:
                receipt = await run_in_threadpool(self.service.accept, self.source, delivery, raw,
                                                actor=self.source, authorize=self.authorize)
            except PermissionError:
                raise HTTPException(403, "Mail admission denied", headers=_PRIVATE) from None
            except (ValueError, UnicodeError, RecursionError):
                raise HTTPException(400, "Invalid mail delivery", headers=_PRIVATE) from None
            # No raw MIME, recipient, queue payload, or private identifier.
            return JSONResponse({"accepted": True, "duplicate": not receipt.created},
                                status_code=202 if receipt.created else 200, headers=_PRIVATE)
        return router
