"""Shared strict form intake for OAuth and machine credential endpoints."""
import asyncio
import re
from urllib.parse import parse_qs
from .http_request_size_limit import read_checked_body
from .http_media_type_validation import content_type_from_headers,require_utf8,media_parameter_policy

MAX_BYTES=16384
MAX_MESSAGES=1024


def decode_oauth_form(raw):
    if not isinstance(raw,bytes) or len(raw)>MAX_BYTES:
        raise ValueError("Invalid OAuth form")
    try:
        text=raw.decode("utf-8",errors="strict")
        if re.search(r"%(?![a-fA-F0-9]{2})",text):
            raise ValueError("Invalid percent encoding")
        fields=parse_qs(text,keep_blank_values=True,strict_parsing=True,
                        encoding="utf-8",errors="strict",max_num_fields=16)
        if any(len(v)!=1 or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",k)
               or any(ord(c)<32 or ord(c)==127 for c in v[0]) for k,v in fields.items()):
            raise ValueError("Invalid OAuth form fields")
        return {k:v[0] for k,v in fields.items()}
    except (ValueError,UnicodeError):
        raise ValueError("Invalid OAuth form") from None


async def read_oauth_form(request,*,timeout=10):
    from .http_request_size_limit import validate_intake_timeout
    validate_intake_timeout(timeout)
    try:
        media=content_type_from_headers(request.headers.getlist("content-type"))
        if require_utf8(media)!="application/x-www-form-urlencoded":
            raise ValueError("Invalid OAuth media")
        media_parameter_policy(media,allowed=("charset",))
        encodings=request.headers.getlist("content-encoding")
        if encodings and [e.strip().lower() for e in encodings]!=["identity"]:
            raise ValueError("Invalid OAuth encoding")
        # Reuse an already cached body only when no partial stream was read.
        cached=getattr(request,"_body",None)
        if cached is not None:
            async def receive():
                return {"type":"http.request","body":cached,"more_body":False}
        else:
            if getattr(request,"_stream_consumed",False):
                raise ValueError("OAuth stream consumed")
            request._stream_consumed=True
            receive=request.receive
        timer=asyncio.timeout(timeout)
        async with timer:
            raw=await read_checked_body(request.scope,receive,max_bytes=MAX_BYTES,max_messages=MAX_MESSAGES)
        if timer.expired() or raw is None:raise ValueError("Invalid OAuth body")
        result=decode_oauth_form(raw)
        request._body=raw
        return result
    except (ValueError,UnicodeError,OverflowError,TimeoutError):
        raise ValueError("Invalid OAuth form") from None
