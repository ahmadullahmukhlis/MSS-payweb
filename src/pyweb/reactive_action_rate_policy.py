import hashlib
import json
from functools import wraps
from fastapi import HTTPException

def throttle_action(limiter,identity,action):
    if not callable(identity) or not isinstance(action,str) or not action: raise ValueError("Invalid action policy")
    def decorate(handler):
        @wraps(handler)
        def wrapped(*args,**kwargs):
            principal=identity(*args,**kwargs)
            if principal is None: raise HTTPException(401)
            key=hashlib.sha256(json.dumps([action,str(principal)],separators=(",",":")).encode()).hexdigest()
            if not limiter.allow(key): raise HTTPException(429,"Action limit exceeded")
            return handler(*args,**kwargs)
        return wrapped
    return decorate

def action_rate_key(action,principal,*,namespace='reactive'):
    if not isinstance(action,str) or not 1<=len(action)<=160 or not isinstance(namespace,str) or not 1<=len(namespace)<=80 or principal is None:raise ValueError('Invalid identity')
    return hashlib.sha256(json.dumps([namespace,action,str(principal)],separators=(',',':')).encode()).hexdigest()

def action_rate_admit(limiter,action,principal,*,namespace='reactive'):
    if principal is None:raise HTTPException(401,'Authentication required')
    key=action_rate_key(action,principal,namespace=namespace)
    if limiter.allow(key) is not True:raise HTTPException(429,'Action limit exceeded')
    return key

def action_rate_remaining(limiter,action,principal,**options):
    value=limiter.remaining(action_rate_key(action,principal,**options))
    if type(value) is not int or value<0:raise ValueError('Invalid remaining budget')
    return value

def action_rate_report(limiter,action,principal,**options):
    return {'action':action,'remaining':action_rate_remaining(limiter,action,principal,**options)}

def action_rate_decorator(limiter,identity,action,*,namespace='reactive'):
    from .orm_tools import sync_call
    if not callable(identity):raise TypeError('Expected identity')
    def decorate(handler):
        @wraps(handler)
        def wrapped(*args,**kwargs):
            action_rate_admit(limiter,action,sync_call(identity,*args,**kwargs),namespace=namespace)
            return sync_call(handler,*args,**kwargs)
        return wrapped
    return decorate

async def action_async_call(callback,*args,**kwargs):
    from inspect import isawaitable
    result=callback(*args,**kwargs)
    return await result if isawaitable(result) else result

async def action_rate_admit_async(limiter,action,principal,*,namespace='reactive'):
    if principal is None:raise HTTPException(401,'Authentication required')
    key=action_rate_key(action,principal,namespace=namespace)
    if await action_async_call(limiter.allow,key) is not True:raise HTTPException(429,'Action limit exceeded')
    return key

def action_rate_decorator_async(limiter,identity,action,*,namespace='reactive'):
    if not callable(identity):raise TypeError('Expected identity')
    def decorate(handler):
        @wraps(handler)
        async def wrapped(*args,**kwargs):
            principal=await action_async_call(identity,*args,**kwargs)
            await action_rate_admit_async(limiter,action,principal,namespace=namespace)
            return await action_async_call(handler,*args,**kwargs)
        return wrapped
    return decorate

def action_rate_policy_matrix(limiter,principal,actions,*,namespace='reactive'):
    if not isinstance(actions,(tuple,list)) or not 1<=len(actions)<=100 or len(set(actions))!=len(actions):raise ValueError('Invalid actions')
    return {k:action_rate_remaining(limiter,k,principal,namespace=namespace) for k in actions}

def action_rate_authorized_decorator(limiter,identity,action,authorize,*,namespace='reactive'):
    from .orm_tools import sync_call
    if not callable(identity) or not callable(authorize):raise TypeError('Expected callbacks')
    def decorate(handler):
        @wraps(handler)
        def wrapped(*args,**kwargs):
            principal=sync_call(identity,*args,**kwargs)
            if principal is None:raise HTTPException(401)
            if sync_call(authorize,principal,action) is not True:raise HTTPException(403)
            action_rate_admit(limiter,action,principal,namespace=namespace)
            return sync_call(handler,*args,**kwargs)
        return wrapped
    return decorate
