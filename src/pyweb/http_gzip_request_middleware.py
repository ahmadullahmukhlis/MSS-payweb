from gzip import BadGzipFile
import zlib
from starlette.responses import JSONResponse
from .http_content_encoding_policy import gzip_decode
from .http_request_size_limit import read_checked_body,replay_body
from .security_request_content_encoding_policy import unique_encoding

def decode_limits(encoded,decoded):
    if any(type(v) is not int or not 1<=v<=16777216 for v in (encoded,decoded)):
        raise ValueError("Invalid decoding limits")
    return encoded,decoded

def normalize_methods(methods):
    rows=frozenset(methods)
    if not rows or not rows<= {"POST","PUT","PATCH","DELETE"}: raise ValueError("Invalid methods")
    return rows

def encoding_for(scope):
    return unique_encoding(scope.get("headers",[]))

def eligible(scope,methods):
    return scope.get("type")=="http" and scope.get("method") in methods

def rewrite_scope(scope,length):
    if type(length) is not int or length<0: raise ValueError("Invalid length")
    headers=[(k,v) for k,v in scope.get("headers",[]) if k.lower() not in (b"content-encoding",b"content-length")]
    return {**scope,"headers":[*headers,(b"content-length",str(length).encode())]}

def decode_gzip_body(raw,encoded,decoded):
    decode_limits(encoded,decoded)
    try: return gzip_decode(raw,maximum=decoded,max_input=encoded)
    except (BadGzipFile,EOFError,zlib.error) as exc: raise ValueError("Invalid gzip body") from exc

async def read_gzip(scope,receive,encoded,decoded):
    raw=await read_checked_body(scope,receive,max_bytes=encoded)
    return None if raw is None else decode_gzip_body(raw,encoded,decoded)

def rejection(status):
    if status not in (400,413,415): raise ValueError("Invalid status")
    return JSONResponse({"detail":"Invalid or unsupported encoded body"},status_code=status,headers={"Cache-Control":"no-store","Accept-Encoding":"gzip, identity"})

class GzipRequestMiddleware:
    def __init__(self,app,*,max_encoded=1048576,max_decoded=4194304,methods=("POST","PUT","PATCH")):
        self.app=app
        self.encoded,self.decoded=decode_limits(max_encoded,max_decoded)
        self.methods=normalize_methods(methods)
    async def __call__(self,scope,receive,send):
        if scope.get("type")!="http": return await self.app(scope,receive,send)
        try: encoding=encoding_for(scope)
        except ValueError: return await rejection(400)(scope,receive,send)
        if encoding in (None,"identity"): return await self.app(scope,receive,send)
        if encoding!="gzip" or not eligible(scope,self.methods):
            return await rejection(415)(scope,receive,send)
        try: raw=await read_gzip(scope,receive,self.encoded,self.decoded)
        except OverflowError: return await rejection(413)(scope,receive,send)
        except ValueError: return await rejection(400)(scope,receive,send)
        if raw is not None: return await self.app(rewrite_scope(scope,len(raw)),replay_body(raw,receive),send)

def install_gzip_requests(app,**options):
    app.add_middleware(GzipRequestMiddleware,**options)
    return app
