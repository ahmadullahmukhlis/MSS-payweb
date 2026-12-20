from fastapi import Response

def apply_no_store(response,*,clear_validators=True):
    if type(clear_validators) is not bool:raise ValueError("Invalid cache policy")
    response.headers["Cache-Control"]="private, no-store"
    response.headers["Pragma"]="no-cache"
    response.headers["Expires"]="Thu, 01 Jan 1970 00:00:00 GMT"
    for name in ("Age","Surrogate-Control","CDN-Cache-Control"):
        if name in response.headers:del response.headers[name]
    if clear_validators:
        for name in ("ETag","Last-Modified"):
            if name in response.headers:del response.headers[name]
    return response

def no_store(response:Response):
    apply_no_store(response)
