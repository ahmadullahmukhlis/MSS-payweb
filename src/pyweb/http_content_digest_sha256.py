import base64
import hashlib
import hmac
import re

def digest_bytes(body):
    return hashlib.sha256(body).digest()


def digest_base64(body):
    return base64.b64encode(digest_bytes(body)).decode('ascii')


def digest_header(body):
    return 'sha-256=:'+digest_base64(body)+':'


def digest_parse(header):
    match=re.fullmatch(r'sha-256=:([A-Za-z0-9+/]{43}=):',header)
    if not match: raise ValueError('Expected single SHA-256 digest')
    raw=base64.b64decode(match[1],validate=True)
    if base64.b64encode(raw).decode('ascii')!=match[1]: raise ValueError('Noncanonical digest')
    return raw


def digest_matches(body,header):
    try: return hmac.compare_digest(digest_bytes(body),digest_parse(header))
    except ValueError: return False


def digest_require(body,header):
    if not digest_matches(body,header): raise ValueError('Content digest mismatch')
    return body


def digest_stream(chunks):
    hasher=hashlib.sha256()
    for chunk in chunks: hasher.update(chunk)
    return hasher.digest()


def digest_stream_header(chunks):
    return 'sha-256=:'+base64.b64encode(digest_stream(chunks)).decode('ascii')+':'


def digest_stream_matches(chunks,header):
    try: expected=digest_parse(header)
    except ValueError: return False
    return hmac.compare_digest(digest_stream(chunks),expected)


def digest_response_headers(body):
    return {'Content-Digest':digest_header(body),'Content-Length':str(len(body))}

def digest_bounded_stream(chunks,*,maximum=10485760):
    if type(maximum) is not int or not 0<=maximum<=1073741824: raise ValueError("Invalid byte budget")
    h=hashlib.sha256();count=0
    for index,chunk in enumerate(chunks):
        if index>=1000000 or not isinstance(chunk,bytes): raise ValueError("Invalid chunks")
        count+=len(chunk)
        if count>maximum: raise ValueError("Byte budget exceeded")
        h.update(chunk)
    return count,h.digest()

def digest_bounded_header(chunks,**options):
    count,raw=digest_bounded_stream(chunks,**options)
    return {"Content-Length":str(count),"Content-Digest":"sha-256=:"+base64.b64encode(raw).decode("ascii")+":"}

def digest_require_stream(chunks,header,*,maximum=10485760,expected_length=None):
    expected=digest_parse(header)
    count,raw=digest_bounded_stream(chunks,maximum=maximum)
    if not hmac.compare_digest(raw,expected) or expected_length is not None and (type(expected_length) is not int or count!=expected_length): raise ValueError("Content verification failed")
    return count

def digest_file_chunks(stream,*,size=65536):
    if type(size) is not int or not 1<=size<=1048576: raise ValueError("Invalid chunk size")
    while True:
        chunk=stream.read(size)
        if not isinstance(chunk,bytes): raise TypeError("Expected binary stream")
        if not chunk: return
        yield chunk

def digest_file_header(stream,*,maximum=10485760,size=65536):
    return digest_bounded_header(digest_file_chunks(stream,size=size),maximum=maximum)

def digest_require_file(stream,header,*,maximum=10485760,size=65536,expected_length=None):
    return digest_require_stream(digest_file_chunks(stream,size=size),header,maximum=maximum,expected_length=expected_length)

def digest_json_header(value,*,maximum=1048576):
    import json
    body=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
    return digest_bounded_header([body],maximum=maximum)

def digest_hex_to_header(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-fA-F0-9]{64}",value): raise ValueError("Invalid digest")
    return "sha-256=:"+base64.b64encode(bytes.fromhex(value)).decode("ascii")+":"

def digest_header_hex(header):
    return digest_parse(header).hex()

def digest_verified_body(chunks,header,*,maximum=1048576):
    if type(maximum) is not int or not 0<=maximum<=10485760: raise ValueError("Invalid body budget")
    parts=[]
    def collect():
        for chunk in chunks:
            yield chunk
            parts.append(chunk)
    digest_require_stream(collect(),header,maximum=maximum)
    return b"".join(parts)


async def digest_async_stream(chunks,*,maximum=10485760,max_chunks=100000):
    """Hash an async binary stream and close its iterator even on failure."""
    if type(maximum) is not int or not 0<=maximum<=1073741824 or type(max_chunks) is not int or not 1<=max_chunks<=1000000:
        raise ValueError("Invalid stream budget")
    hasher=hashlib.sha256()
    count=total=0
    iterator=aiter(chunks)
    try:
        async for chunk in iterator:
            count+=1
            if count>max_chunks or not isinstance(chunk,bytes):
                raise ValueError("Invalid chunks")
            total+=len(chunk)
            if total>maximum:raise ValueError("Byte budget exceeded")
            hasher.update(chunk)
    finally:
        close=getattr(iterator,"aclose",None)
        if callable(close):await close()
    return total,hasher.digest()


async def digest_async_header(chunks,**limits):
    size,raw=await digest_async_stream(chunks,**limits)
    return {"Content-Length":str(size),"Content-Digest":"sha-256=:"+base64.b64encode(raw).decode("ascii")+":"}


async def digest_async_require(chunks,header,*,expected_length=None,maximum=10485760,max_chunks=100000):
    if not isinstance(header,str):raise ValueError("Invalid digest header")
    expected=digest_parse(header)
    if expected_length is not None and (type(expected_length) is not int or not 0<=expected_length<=maximum):
        raise ValueError("Invalid expected length")
    size,raw=await digest_async_stream(chunks,maximum=maximum if expected_length is None else expected_length,max_chunks=max_chunks)
    if not hmac.compare_digest(raw,expected) or expected_length is not None and size!=expected_length:
        raise ValueError("Content verification failed")
    return size


def digest_from_headers(headers):
    from itertools import islice
    rows=tuple(islice(headers,1001))
    if len(rows)>1000:raise ValueError("Header budget exceeded")
    values=[v.decode("ascii") for k,v in rows if k.lower()==b"content-digest"]
    if len(values)!=1:raise ValueError("Expected one Content-Digest")
    digest_parse(values[0])
    return values[0]

def digest_response(body,*,media_type="application/octet-stream",maximum=1048576):
    from starlette.responses import Response
    if not isinstance(body,bytes):raise TypeError("Expected bytes")
    headers=digest_bounded_header([body],maximum=maximum)
    return Response(body,media_type=media_type,headers=headers)

def digest_verify_response(response,*,maximum=1048576):
    raw=response.content
    return digest_verified_body([raw],digest_from_headers(response.headers.raw),maximum=maximum)

def digest_response_report(response,*,maximum=1048576):
    raw=digest_verify_response(response,maximum=maximum)
    return {"bytes":len(raw),"sha256":digest_bytes(raw).hex()}

def digest_require_asgi_body(headers,chunks,*,maximum=1048576):
    return digest_verified_body(chunks,digest_from_headers(headers),maximum=maximum)
