from fastapi import HTTPException
MAX_REVISION=2**63-1
def require_revision(expected,actual):
    if type(expected) is not int or type(actual) is not int or not 0<=expected<MAX_REVISION or not 0<=actual<MAX_REVISION: raise HTTPException(422,"Invalid revision")
    if expected!=actual: raise HTTPException(409,"Component state changed")
    return actual+1
def revisioned_action(load_revision,apply):
    if not callable(load_revision) or not callable(apply): raise TypeError("Revision callbacks required")
    def handler(user,data):
        expected=getattr(data,"revision",None)
        if type(expected) is not int or not 0<=expected<MAX_REVISION: raise HTTPException(422,"Invalid revision")
        revision=load_revision(user,data)
        next_revision=require_revision(expected,revision)
        if apply(user,data,revision,next_revision) is not True: raise HTTPException(409,"Component state changed")
    return handler
