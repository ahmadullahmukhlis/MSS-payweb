import re
from uuid import uuid4

def request_id(value=None):
    if value is None:
        return uuid4().hex
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}",value):
        raise ValueError("Invalid request identifier")
    return value

class RequestIdMiddleware:
    def __init__(self,app):
        self.app=app
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        identifier=request_id()
        scope.setdefault("state",{})["request_id"]=identifier
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower()!=b"x-request-id"]
                message={**message,"headers":headers+[(b"x-request-id",identifier.encode("ascii"))]}
            await send(message)
        await self.app(scope,receive,wrapped)


def request_id_header(values,*,trust=False):
    from itertools import islice
    if type(trust) is not bool or isinstance(values,(str,bytes)): raise ValueError('Invalid request ID policy')
    rows=tuple(islice(values,2))
    if not trust:return request_id()
    if len(rows)>1:raise ValueError('Ambiguous request ID')
    return request_id(rows[0]) if rows else request_id()


def request_id_from_scope(scope,*,trust=False):
    from itertools import islice
    rows=tuple(islice(scope.get('headers',()),1001))
    if len(rows)>1000:raise ValueError('Header budget exceeded')
    return request_id_header((v.decode('ascii') for k,v in rows if k.lower()==b'x-request-id') if trust else (),trust=trust)


def current_request_id(request):
    value=getattr(request.state,'request_id',None)
    if value is None:raise RuntimeError('Request ID middleware required')
    return request_id(value)


def request_id_response(response,identifier):
    response.headers['X-Request-ID']=request_id(identifier)
    return response


def request_id_headers(identifier,headers=None):
    if headers is not None and not isinstance(headers,dict):raise TypeError('Expected headers')
    return {**{k:v for k,v in (headers or {}).items() if k.lower()!='x-request-id'},'X-Request-ID':request_id(identifier)}


def request_id_log_context(request,fields=None):
    if fields is not None and not isinstance(fields,dict):raise TypeError('Expected fields')
    return {**(fields or {}),'request_id':current_request_id(request)}


def request_id_message(message,identifier):
    identifier=request_id(identifier)
    if message.get('type')!='http.response.start':return message
    return {**message,'headers':[(k,v) for k,v in message.get('headers',[]) if k.lower()!=b'x-request-id']+[(b'x-request-id',identifier.encode('ascii'))]}


def request_id_scope(scope,identifier):
    identifier=request_id(identifier)
    return {**scope,'state':{**scope.get('state',{}),'request_id':identifier}}


def correlation_middleware(app,*,trust_inbound=False):
    if type(trust_inbound) is not bool:raise ValueError('Invalid trust policy')
    async def wrapped(scope,receive,send):
        if scope['type']!='http':return await app(scope,receive,send)
        try:identifier=request_id_from_scope(scope,trust=trust_inbound)
        except (ValueError,UnicodeError):identifier=request_id()
        async def response_send(message):await send(request_id_message(message,identifier))
        await app(request_id_scope(scope,identifier),receive,response_send)
    return wrapped


def install_request_correlation(app,*,trust_inbound=False):
    if type(trust_inbound) is not bool:raise ValueError('Invalid trust policy')
    app.add_middleware(correlation_middleware,trust_inbound=trust_inbound)
    return app

def request_id_valid(value):
    if value is None: return False
    try: request_id(value);return True
    except ValueError: return False

def request_id_scope_value(scope):
    value=scope.get('state',{}).get('request_id')
    if not request_id_valid(value): raise RuntimeError('Missing request ID')
    return value

def request_id_inbound_values(scope):
    from itertools import islice
    rows=tuple(islice(scope.get('headers',()),1001))
    if len(rows)>1000:raise ValueError('Header budget exceeded')
    values=[]
    for row in rows:
        if not isinstance(row,(tuple,list)) or len(row)!=2:
            raise ValueError('Invalid header')
        key,value=row
        if not isinstance(key,bytes) or not isinstance(value,bytes):
            raise ValueError('Invalid header')
        if key.lower()==b'x-request-id':
            if len(value)>64:raise ValueError('Invalid request identifier')
            values.append(value.decode('ascii'))
    return tuple(values)

def _trusted_candidate(scope):
    try:
        rows=request_id_inbound_values(scope)
        if len(rows)==1 and request_id_valid(rows[0]):return rows[0]
    except (ValueError,TypeError,UnicodeError):
        pass
    return None

def request_id_select(scope,*,authorize=None):
    from inspect import isawaitable,iscoroutine
    if authorize is not None and not callable(authorize):raise TypeError('Expected trust callback')
    if authorize is not None:
        candidate=_trusted_candidate(scope)
        if candidate is not None:
            result=authorize(scope)
            if isawaitable(result):
                if iscoroutine(result):result.close()
                raise TypeError('Use asynchronous request ID selection for async authorization')
            if result is True:return {'id':candidate,'source':'trusted'}
    return {'id':request_id(),'source':'generated'}

async def request_id_select_async(scope,*,authorize=None):
    """Accept exactly one valid inbound ID only after explicit trust approval."""
    from inspect import isawaitable,iscoroutinefunction
    from starlette.concurrency import run_in_threadpool
    if authorize is not None and not callable(authorize):raise TypeError('Expected trust callback')
    if authorize is not None:
        candidate=_trusted_candidate(scope)
        if candidate is not None:
            try:
                decision=await authorize(scope) if iscoroutinefunction(authorize) else await run_in_threadpool(authorize,scope)
                if isawaitable(decision):decision=await decision
            except Exception:
                # Correlation remains available even if trust policy is unavailable.
                decision=False
            if decision is True:return {'id':candidate,'source':'trusted'}
    return {'id':request_id(),'source':'generated'}

def request_id_context(scope,fields=None):
    if fields is not None and not isinstance(fields,dict): raise TypeError('Expected fields')
    return {**(fields or {}),'request_id':request_id_scope_value(scope)}

def request_id_trusted_middleware(app,*,authorize=None):
    if not callable(app) or authorize is not None and not callable(authorize): raise TypeError('Invalid middleware')
    async def wrapped(scope,receive,send):
        if scope['type']!='http': return await app(scope,receive,send)
        row=await request_id_select_async(scope,authorize=authorize);current=request_id_scope(scope,row['id']);current['state']['request_id_source']=row['source']
        async def output(message): await send(request_id_message(message,row['id']))
        return await app(current,receive,output)
    return wrapped

def request_id_install_trusted(app,*,authorize=None):
    if authorize is not None and not callable(authorize): raise TypeError('Expected trust callback')
    app.add_middleware(request_id_trusted_middleware,authorize=authorize)
    return app

def request_id_response_value(response):
    value=response.headers.get('X-Request-ID')
    if not request_id_valid(value): raise ValueError('Invalid response request ID')
    return value

def request_id_require_response(response,expected):
    if not request_id_valid(expected) or request_id_response_value(response)!=expected: raise ValueError('Request ID mismatch')
    return expected

def request_id_header_consistency(scope,response):
    return request_id_scope_value(scope)==request_id_response_value(response)

def correlation_context_variable():
    return _request_context_id

from contextvars import ContextVar
_request_context_id=ContextVar("pyweb_request_id",default=None)

def correlation_current():
    value=_request_context_id.get()
    if not request_id_valid(value):raise RuntimeError("No request context")
    return value

def correlation_bind(identifier):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        token=_request_context_id.set(request_id(identifier))
        try:yield correlation_current()
        finally:_request_context_id.reset(token)
    return scope()

def correlation_optional():
    return _request_context_id.get()

def correlation_outbound(headers=None):
    return request_id_headers(correlation_current(),headers)

def correlation_fields(fields=None):
    if fields is not None and not isinstance(fields,dict):raise TypeError("Expected fields")
    return {**(fields or {}),"request_id":correlation_current()}

def correlation_call(handler,*args,**kwargs):
    if not callable(handler):raise TypeError("Expected handler")
    return handler(correlation_outbound(),*args,**kwargs)

async def correlation_async_call(handler,*args,**kwargs):
    if not callable(handler):raise TypeError("Expected handler")
    return await handler(correlation_outbound(),*args,**kwargs)

def correlation_context_middleware(app,*,authorize=None):
    if not callable(app):raise TypeError("Expected application")
    async def scoped(scope,receive,send):
        if scope["type"]!="http":return await app(scope,receive,send)
        with correlation_bind(request_id_scope_value(scope)):
            return await app(scope,receive,send)
    return request_id_trusted_middleware(scoped,authorize=authorize)

def correlation_install_context(app,*,authorize=None):
    if authorize is not None and not callable(authorize):raise TypeError("Expected trust callback")
    app.add_middleware(correlation_context_middleware,authorize=authorize)
    return app


def request_id_source_value(scope):
    source=scope.get('state',{}).get('request_id_source')
    if source not in ('trusted','generated'):raise ValueError('Invalid request ID source')
    return source

def request_correlation_document(scope):
    return {'request_id':request_id_scope_value(scope),'source':request_id_source_value(scope)}

def request_correlation_validate(document):
    if not isinstance(document,dict) or set(document)!={'request_id','source'} or not request_id_valid(document['request_id']) or document['source'] not in ('trusted','generated'):raise ValueError('Invalid correlation document')
    return dict(document)

def request_correlation_restore(scope,document):
    row=request_correlation_validate(document);result=request_id_scope(scope,row['request_id']);result['state']['request_id_source']=row['source']
    return result

def request_correlation_outbound(scope,headers=None):
    row=request_correlation_document(scope)
    return request_id_headers(row['request_id'],headers)

def request_correlation_response(scope,response):
    return request_id_response(response,request_id_scope_value(scope))

def request_correlation_require(scope,response):
    return request_id_require_response(response,request_id_scope_value(scope))

def request_correlation_log(scope,fields=None):
    if fields is not None and not isinstance(fields,dict):raise TypeError('Expected fields')
    row=request_correlation_document(scope)
    return {**(fields or {}),'request_id':row['request_id'],'request_id_source':row['source']}

def request_correlation_inventory(documents):
    from itertools import islice
    rows=tuple(islice(documents,1001))
    if len(rows)>1000:raise ValueError('Inventory exceeded')
    return tuple(request_correlation_validate(v) for v in rows)

def request_correlation_counts(documents):
    from collections import Counter
    return dict(Counter(v['source'] for v in request_correlation_inventory(documents)))


def request_correlation_collision_report(documents):
    """Identify repeated identifiers and distinguish their provenance."""
    from collections import Counter
    rows=request_correlation_inventory(documents)
    grouped={}
    for row in rows:
        grouped.setdefault(row["request_id"],[]).append(row["source"])
    duplicates={identifier:{"count":len(sources),"sources":dict(Counter(sources))}
                for identifier,sources in grouped.items() if len(sources)>1}
    return {"total":len(rows),"unique":len(grouped),"duplicates":duplicates,
            "mixed_source_ids":tuple(identifier for identifier,value in duplicates.items()
                                     if len(value["sources"])>1)}
