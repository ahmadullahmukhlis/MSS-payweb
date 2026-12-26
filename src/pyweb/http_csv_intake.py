"""FastAPI CSV request dependency, with explicit authorization before body reads."""
from fastapi import Request,Depends,HTTPException
from starlette.concurrency import run_in_threadpool
from .csv_import_admission import admit_typed_csv
from .csv_records import validate_header
from .orm_tools import sync_call
import asyncio
from inspect import isawaitable,iscoroutinefunction

def csv_intake_policy(header,*,parsers=None,max_bytes=1048576,max_rows=1000,max_cell_bytes=4096,seconds=10,allow_blank=True):
    header=validate_header(header)
    parsers={} if parsers is None else parsers
    if not isinstance(parsers,dict) or not parsers.keys()<=set(header) or any(not callable(v) for v in parsers.values()):raise ValueError("Invalid CSV parsers")
    if type(max_bytes) is not int or not 1<=max_bytes<=10485760 or type(max_rows) is not int or not 1<=max_rows<=100000 or type(max_cell_bytes) is not int or not 1<=max_cell_bytes<=max_bytes or type(allow_blank) is not bool or type(seconds) not in (int,float) or not 0<seconds<=120:raise ValueError("Invalid intake limits")
    return dict(header=header,parsers=dict(parsers),max_bytes=max_bytes,max_rows=max_rows,max_cell_bytes=max_cell_bytes,seconds=seconds,allow_blank=allow_blank)

def csv_intake_error(status):
    messages={400:"Invalid CSV request",403:"Forbidden",408:"CSV request timed out",413:"CSV request too large",415:"CSV content required",422:"CSV validation failed"}
    if status not in messages:raise ValueError("Invalid status")
    return HTTPException(status,messages[status],headers={"Cache-Control":"no-store"})

def csv_intake_content_type(request):
    values=request.headers.getlist("content-type")
    if len(values)!=1:raise csv_intake_error(415)
    parts=[s.strip().lower() for s in values[0].split(";")]
    if parts[0]!="text/csv" or len(parts)>2 or len(parts)==2 and parts[1] not in ("charset=utf-8",'charset="utf-8"'):
        raise csv_intake_error(415)
    enc=request.headers.getlist("content-encoding")
    if enc and enc!=["identity"]:raise csv_intake_error(415)

def csv_intake_length(request,maximum):
    values=request.headers.getlist("content-length")
    if len(values)>1:raise csv_intake_error(400)
    if not values:return None
    v=values[0]
    if not v.isascii() or not v.isdigit() or len(v)>20:raise csv_intake_error(400)
    n=int(v)
    if n>maximum:raise csv_intake_error(413)
    return n

async def csv_intake_read(request,*,maximum,seconds):
    if type(maximum) is not int or not 1<=maximum<=10485760 or type(seconds) not in (int,float) or not 0<seconds<=120:raise ValueError("Invalid read limits")
    csv_intake_content_type(request);declared=csv_intake_length(request,maximum)
    from .http_request_size_limit import read_checked_body
    from starlette.requests import ClientDisconnect
    timer=asyncio.timeout(seconds)
    try:
        async with timer:
            result=await read_checked_body(request.scope,request.receive,max_bytes=maximum,max_messages=10000)
        if result is None:raise ValueError("Disconnected")
    except TimeoutError:
        if timer.expired():raise csv_intake_error(408) from None
        raise
    except OverflowError:raise csv_intake_error(413) from None
    except (ValueError,ClientDisconnect):raise csv_intake_error(400) from None
    if declared is not None and declared!=len(result):raise csv_intake_error(400)
    return bytes(result)

def csv_intake_parse(raw,policy):
    if not isinstance(raw,bytes) or len(raw)>policy["max_bytes"]:raise csv_intake_error(413)
    options={k:v for k,v in policy.items() if k!="seconds"}
    try:return admit_typed_csv(raw.decode("utf-8-sig"),**options)
    except (ValueError,UnicodeError,OverflowError):raise csv_intake_error(422) from None

def csv_intake_unique(rows,keys):
    if not isinstance(keys,(list,tuple)) or not keys or len(keys)>32 or len(set(keys))!=len(keys):raise ValueError("Invalid unique key selection")
    seen=set()
    for row in rows:
        try:key=tuple(row[k] for k in keys)
        except KeyError:raise ValueError("Unknown unique key") from None
        try:
            if key in seen:raise csv_intake_error(422)
            seen.add(key)
        except TypeError:raise csv_intake_error(422) from None
    return rows

async def csv_intake_resolve(request,user,policy,authorize,*,unique=()):
    if user is None:raise csv_intake_error(403)
    if iscoroutinefunction(authorize):decision=await authorize(user,request)
    else:
        decision=await run_in_threadpool(authorize,user,request)
        if isawaitable(decision):decision=await decision
    if decision is not True:raise csv_intake_error(403)
    raw=await csv_intake_read(request,maximum=policy["max_bytes"],seconds=policy["seconds"])
    rows=await run_in_threadpool(csv_intake_parse,raw,policy)
    return await run_in_threadpool(csv_intake_unique,rows,unique) if unique else rows

def csv_intake_dependency(current_user,authorize,header,*,unique=(),**limits):
    if not callable(current_user) or not callable(authorize):raise TypeError("Authentication and policy required")
    policy=csv_intake_policy(header,**limits)
    if not isinstance(unique,(list,tuple)) or len(unique)>32 or len(set(unique))!=len(unique) or not set(unique)<=set(policy["header"]):raise ValueError("Invalid unique fields")
    unique=tuple(unique)
    async def admitted(request:Request,user=Depends(current_user)):
        return await csv_intake_resolve(request,user,policy,authorize,unique=unique)
    return admitted

def csv_intake_router(current_user,authorize,header,handler,*,path="/import",unique=(),**limits):
    from fastapi import APIRouter
    if not callable(handler) or not isinstance(path,str) or not path.startswith("/") or path.startswith("//"):raise ValueError("Invalid import endpoint")
    dependency=csv_intake_dependency(current_user,authorize,header,unique=unique,**limits)
    router=APIRouter()
    @router.post(path)
    def execute(rows=Depends(dependency)):
        return sync_call(handler,rows)
    return router
