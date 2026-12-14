from fastapi import HTTPException
def require_revision(expected,actual):
    if type(expected) is not int or type(actual) is not int or expected<0 or actual<0:raise HTTPException(422,"Invalid revision")
    if expected!=actual:raise HTTPException(409,"Component state changed")
    return actual+1
def revisioned_action(load_revision,apply):
    def handler(user,data):
        # Application callback must perform compare-and-swap in its own transaction.
        revision=load_revision(user,data)
        next_revision=require_revision(data.revision,revision)
        if apply(user,data,revision,next_revision) is not True:raise HTTPException(409,"Component state changed")
    return handler
