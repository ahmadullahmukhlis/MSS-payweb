import asyncio
import math
from dataclasses import dataclass
from starlette.responses import JSONResponse
from .http_request_size_limit import read_checked_body, replay_body, validate_body_budget, validate_message_budget

def body_deadline(seconds):
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=300:
        raise ValueError('Invalid request body deadline')
    return float(seconds)

def intake_policy(*,max_bytes=1048576,max_messages=10000,seconds=10):
    return {'max_bytes':validate_body_budget(max_bytes),'max_messages':validate_message_budget(max_messages),'seconds':body_deadline(seconds)}

def intake_route(method,path):
    if method not in ('GET','HEAD','POST','PUT','PATCH','DELETE','OPTIONS') or not isinstance(path,str) or not path.startswith('/') or path.startswith('//') or len(path)>2048 or any(c in path for c in ('?','#','\\')) or any(ord(c)<32 or ord(c)==127 for c in path):
        raise ValueError('Invalid intake route')
    return method,path

def intake_routes(routes):
    if not isinstance(routes,dict) or len(routes)>200:
        raise ValueError('Invalid route policy')
    result={}
    for key,value in routes.items():
        if not isinstance(key,tuple) or len(key)!=2 or not isinstance(value,dict):
            raise ValueError("Invalid route policy entry")
        if not value.keys()<={"max_bytes","max_messages","seconds"}:
            raise ValueError("Unknown route policy option")
        result[intake_route(*key)]=intake_policy(**value)
    return result

def select_intake_policy(scope,routes,default):
    if scope.get('type')!='http':raise ValueError('Expected HTTP scope')
    return dict(routes.get((scope.get('method'),scope.get('path')),default))

class BodyIntakeTimeout(TimeoutError):
    pass

async def read_body_deadline(scope,receive,*,max_bytes=1048576,max_messages=10000,seconds=10):
    policy=intake_policy(max_bytes=max_bytes,max_messages=max_messages,seconds=seconds)
    timer=asyncio.timeout(policy.pop('seconds'))
    try:
        async with timer:
            return await read_checked_body(scope,receive,**policy)
    except TimeoutError as exc:
        if timer.expired():
            raise BodyIntakeTimeout("Request body timed out") from exc
        raise

def intake_response(status):
    messages={400:'Invalid request body',408:'Request body timed out',413:'Request body too large'}
    if status not in messages:raise ValueError('Invalid intake status')
    return JSONResponse({'detail':messages[status]},status_code=status,headers={'Cache-Control':'no-store'})

async def intake_admission(scope,receive,policy):
    try:
        body=await read_body_deadline(scope,receive,**policy)
    except BodyIntakeTimeout:return None,intake_response(408)
    except OverflowError:return None,intake_response(413)
    except ValueError:return None,intake_response(400)
    return body,None

def body_deadline_middleware(app,*,routes=None,default=None,ceiling=None):
    if not callable(app):raise TypeError('ASGI app required')
    policies=intake_routes({} if routes is None else routes)
    if default is not None and (not isinstance(default,dict) or not default.keys()<={"max_bytes","max_messages","seconds"}):
        raise ValueError("Invalid default intake policy")
    fallback=intake_policy(**({} if default is None else default))
    if ceiling is not None:
        fallback=intake_restrict(fallback,ceiling)
        policies={key:intake_restrict(value,ceiling) for key,value in policies.items()}
    async def middleware(scope,receive,send):
        if scope['type']!='http':return await app(scope,receive,send)
        body,error=await intake_admission(scope,receive,select_intake_policy(scope,policies,fallback))
        if error is not None:return await error(scope,receive,send)
        if body is not None:return await app(scope,replay_body(body,receive),send)
    return middleware

def install_body_deadline(app,**policy):
    from fastapi import FastAPI
    if not isinstance(app,FastAPI):raise TypeError('FastAPI application required')
    # The wrapper is a Starlette-compatible middleware factory.
    app.add_middleware(body_deadline_middleware,**policy)
    return app


def intake_restrict(policy,ceiling):
    """Clamp all three intake dimensions to a validated global ceiling."""
    for value in (policy,ceiling):
        if not isinstance(value,dict) or set(value)!={"max_bytes","max_messages","seconds"}:
            raise ValueError("Expected complete intake policy")
    a,b=intake_policy(**policy),intake_policy(**ceiling)
    return {key:min(a[key],b[key]) for key in a}
