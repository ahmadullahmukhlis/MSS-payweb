import hashlib
import hmac
from io import BytesIO
from starlette.responses import JSONResponse
from .storage_quarantine_ingest import scan_snapshot
from .orm_tools import sync_call
from .http_request_size_limit import read_checked_body

def upload_limits(maximum):
    if type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError("Invalid upload limit")
    return maximum

def upload_key(value):
    if not isinstance(value,str) or not 1<=len(value)<=255 or value.startswith("/") or any(c in value for c in "\\\x00") or any(p in ("",".","..") for p in value.split("/")):raise ValueError("Invalid upload key")
    return value

def expected_digest(value):
    if value is None:return None
    if not isinstance(value,str) or len(value)!=64 or any(c not in "0123456789abcdefABCDEF" for c in value):raise ValueError("Invalid SHA256")
    return value.lower()

def verify_digest(raw,expected=None):
    actual=hashlib.sha256(raw).hexdigest()
    expected=expected_digest(expected)
    if expected is not None and not hmac.compare_digest(expected,actual):raise ValueError("Digest mismatch")
    return actual

def authorize_upload(authorize,actor,key):
    if actor is None or sync_call(authorize,actor,upload_key(key)) is not True:raise PermissionError("Upload denied")
    return True

def scan_body(raw,scanner,maximum):
    if not isinstance(raw,bytes) or len(raw)>upload_limits(maximum):raise ValueError("Upload exceeds budget")
    return scan_snapshot(BytesIO(raw),scanner,max_bytes=maximum)

def publish_body(storage,key,raw,scanner,*,maximum=1048576,expected=None):
    key=upload_key(key)
    digest=verify_digest(raw,expected)
    snapshot,manifest=scan_body(raw,scanner,maximum)
    verify_digest(snapshot,digest)
    storage.put_stream(key,[snapshot],max_bytes=maximum,overwrite=False)
    return {"key":key,"bytes":len(snapshot),"sha256":digest}

async def receive_upload(scope,receive,maximum):
    return await read_checked_body(scope,receive,max_bytes=upload_limits(maximum))

def upload_response(report):
    return JSONResponse(report,status_code=201,headers={"Cache-Control":"no-store"})

def upload_endpoint(storage,scanner,authorize,actor_resolver,key_resolver,*,maximum=1048576):
    from starlette.requests import Request
    from starlette.concurrency import run_in_threadpool
    upload_limits(maximum)
    async def endpoint(request:Request):
        actor=await run_in_threadpool(sync_call,actor_resolver,request)
        key=await run_in_threadpool(sync_call,key_resolver,request)
        try:
            authorize_upload(authorize,actor,key)
            values=request.headers.getlist("x-content-sha256")
            if len(values)>1:raise ValueError("Ambiguous digest")
            expected=expected_digest(values[0] if values else None)
            raw=await receive_upload(request.scope,request.receive,maximum)
            if raw is None:return JSONResponse({"detail":"Disconnected"},status_code=400)
            report=await run_in_threadpool(publish_body,storage,key,raw,scanner,maximum=maximum,expected=expected)
            return upload_response(report)
        except PermissionError:return JSONResponse({"detail":"Upload denied"},status_code=403)
        except FileExistsError:return JSONResponse({"detail":"Already exists"},status_code=409)
        except OverflowError:return JSONResponse({"detail":"Upload exceeds budget"},status_code=413)
        except ValueError:return JSONResponse({"detail":"Invalid upload"},status_code=400)
    return endpoint
