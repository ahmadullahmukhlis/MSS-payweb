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
