import json
from fastapi import Request,HTTPException,Depends,APIRouter
from starlette.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from .http_idempotency_fingerprint import require_single_key,fingerprint
from .persistent_idempotency_records import execute_atomic,record_clean_transaction
from .http_json_body_strict import strict_json_object
from .orm_tools import sync_call


def endpoint_key(headers):
    return require_single_key(headers.getlist('idempotency-key'))

def endpoint_principal(actor,principal_for):
    if actor is None or not callable(principal_for):raise PermissionError('Authentication required')
    principal=sync_call(principal_for,actor)
    if not isinstance(principal,str) or not 1<=len(principal)<=512 or any(ord(c)<32 or ord(c)==127 for c in principal):raise PermissionError('Principal unavailable')
    return principal

def endpoint_fingerprint(request,body,principal):
    query=request.scope.get('query_string',b'').decode('ascii')
    return fingerprint(request.method,request.url.path,body,principal=principal,query=query)

def endpoint_result(status,body,*,maximum=1048576):
    if type(status) is not int or status not in (200,201,202) or type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError('Invalid result status or budget')
    raw=json.dumps({'status':status,'body':body},ensure_ascii=False,allow_nan=False,separators=(',',':'))
    if len(raw.encode())>maximum:raise ValueError('Response budget exceeded')
    return json.loads(raw)

def endpoint_response(record,replayed,*,maximum=1048576):
    if not isinstance(record,dict) or set(record)!={'status','body'} or type(replayed) is not bool:raise ValueError('Invalid replay record')
    row=endpoint_result(**record,maximum=maximum)
    return JSONResponse(row['body'],status_code=row['status'],headers={'Cache-Control':'no-store','Idempotency-Replayed':'true' if replayed else 'false'})

def endpoint_authorize(actor,body,authorize):
    if actor is None or not callable(authorize) or sync_call(authorize,actor,body) is not True:raise PermissionError('Operation denied')
    return True

def endpoint_execute(db,actor,body,*,principal,key,digest,authorize,operation,maximum=1048576):
    endpoint_authorize(actor,body,authorize)
    if not callable(operation):raise TypeError('Operation required')
    with db.transaction() as session:
        record_clean_transaction(session)
        def work(s):
            value=sync_call(operation,s,actor,body)
            if not isinstance(value,dict) or set(value)!={'status','body'}:raise ValueError('Invalid operation response')
            return endpoint_result(**value,maximum=maximum)
        return execute_atomic(session,principal,key,digest,work,maximum=maximum)

async def endpoint_handle(request,actor,*,db,principal_for,authorize,operation,max_body=65536,max_response=1048576):
    try:principal=endpoint_principal(actor,principal_for);key=endpoint_key(request.headers)
    except PermissionError:raise HTTPException(401,'Authentication required') from None
    except ValueError:raise HTTPException(400,'Invalid idempotency key') from None
    body=await strict_json_object(request,max_bytes=max_body)
    try:digest=endpoint_fingerprint(request,body,principal)
    except ValueError:raise HTTPException(400,'Invalid request identity') from None
    try:record,replayed=await run_in_threadpool(endpoint_execute,db,actor,body,principal=principal,key=key,digest=digest,authorize=authorize,operation=operation,maximum=max_response)
    except PermissionError:raise HTTPException(403,'Operation denied') from None
    except ValueError:raise HTTPException(409,'Operation conflict or invalid result') from None
    return endpoint_response(record,replayed,maximum=max_response)

def endpoint_handler(db,current_user,*,principal_for,authorize,operation,max_body=65536,max_response=1048576):
    if any(not callable(v) for v in (current_user,principal_for,authorize,operation)):raise TypeError('Endpoint callbacks required')
    async def handler(request:Request,actor=Depends(current_user)):
        return await endpoint_handle(request,actor,db=db,principal_for=principal_for,authorize=authorize,operation=operation,max_body=max_body,max_response=max_response)
    return handler

def idempotent_router(path,db,current_user,*,method='POST',**options):
    if method not in ('POST','PUT','PATCH','DELETE') or not isinstance(path,str) or not path.startswith('/') or path.startswith('//'):raise ValueError('Invalid mutation route')
    router=APIRouter();router.add_api_route(path,endpoint_handler(db,current_user,**options),methods=[method]);return router
