import json
import re
import time
from starlette.responses import JSONResponse
from .webhook_rotating_signature_keys import verify_rotation_header
from .persistent_webhook_inbox import inbox_consume_atomic
from .http_request_size_limit import read_checked_body
from .storage_atomic_json_document import _pairs,_constant,_float
from .orm_tools import sync_call

def webhook_source(source):
    if not isinstance(source,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",source):raise ValueError("Invalid source")
    return source

def webhook_limit(maximum):
    if type(maximum) is not int or not 1<=maximum<=1048576:raise ValueError("Invalid webhook limit")
    return maximum

def signature_from_headers(headers):
    values=[v for k,v in headers if k.lower()==b"x-webhook-signature"]
    if len(values)!=1 or len(values[0])>2048:raise ValueError("Missing or ambiguous signature")
    return values[0].decode("ascii")

def verified_payload(ring,body,signature,*,now,maximum=1048576):
    if not isinstance(body,bytes) or len(body)>webhook_limit(maximum):raise ValueError("Invalid webhook body")
    if not verify_rotation_header(ring,body,signature,now=now):raise PermissionError("Invalid webhook signature")
    value=json.loads(body.decode("utf-8"),object_pairs_hook=_pairs,parse_constant=_constant,parse_float=_float)
    if not isinstance(value,dict):raise ValueError("Expected event object")
    return value

def event_identity(payload,field="id"):
    value=payload.get(field)
    if not isinstance(value,str) or not 1<=len(value)<=512 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid event identity")
    return value

def consume_verified(database,source,payload,handler,*,identity_field="id"):
    source=webhook_source(source)
    identity=event_identity(payload,identity_field)
    with database.transaction() as session:
        return inbox_consume_atomic(session,source,identity,payload,handler)

async def read_webhook(scope,receive,maximum):
    return await read_checked_body(scope,receive,max_bytes=webhook_limit(maximum))

def webhook_receipt(created):
    if type(created) is not bool:raise ValueError("Invalid receipt")
    return JSONResponse({"accepted":True,"duplicate":not created},status_code=200,headers={"Cache-Control":"no-store"})

def signed_webhook_endpoint(database,source,ring,handler,*,maximum=1048576,identity_field="id",clock=time.time):
    from starlette.requests import Request
    from starlette.concurrency import run_in_threadpool
    webhook_source(source);webhook_limit(maximum)
    if not callable(handler) or not callable(clock):raise TypeError("Invalid webhook configuration")
    async def endpoint(request:Request):
        try:
            signature=signature_from_headers(request.scope.get("headers",[]))
            body=await read_webhook(request.scope,request.receive,maximum)
            if body is None:raise ValueError("Disconnected")
            payload=verified_payload(ring,body,signature,now=int(clock()),maximum=maximum)
            created=await run_in_threadpool(consume_verified,database,source,payload,handler,identity_field=identity_field)
            return webhook_receipt(created)
        except PermissionError:return JSONResponse({"detail":"Webhook denied"},status_code=401)
        except OverflowError:return JSONResponse({"detail":"Webhook exceeds budget"},status_code=413)
        except (ValueError,UnicodeError):return JSONResponse({"detail":"Invalid webhook"},status_code=400)
    return endpoint

def install_signed_webhook(app,path,database,source,ring,handler,**options):
    if not isinstance(path,str) or not path.startswith("/") or path.startswith("//"):raise ValueError("Invalid webhook path")
    app.add_api_route(path,signed_webhook_endpoint(database,source,ring,handler,**options),methods=["POST"],include_in_schema=False)
    return app
