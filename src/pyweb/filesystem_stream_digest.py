import hashlib
from dataclasses import dataclass
@dataclass(frozen=True)
class StreamDigest:
    size:int
    sha256:str
def digest_stream(stream,*,maximum=10485760,chunk_size=65536):
    if type(maximum) is not int or maximum<0 or type(chunk_size) is not int or not 1<=chunk_size<=1048576: raise ValueError("Invalid limits")
    digest=hashlib.sha256()
    size=0
    while True:
        chunk=stream.read(min(chunk_size,maximum-size+1))
        if not isinstance(chunk,bytes): raise TypeError("Expected binary stream")
        if not chunk: break
        size+=len(chunk)
        if size>maximum: raise ValueError("Stream exceeds limit")
        digest.update(chunk)
    return StreamDigest(size,digest.hexdigest())


def verify_stream(stream,expected_sha256,*,expected_size=None,maximum=10485760,chunk_size=65536):
    import re,hmac
    if not isinstance(expected_sha256,str) or not re.fullmatch(r"[0-9a-fA-F]{64}",expected_sha256):raise ValueError("Invalid digest")
    if expected_size is not None and (type(expected_size) is not int or expected_size<0):raise ValueError("Invalid expected size")
    result=digest_stream(stream,maximum=maximum,chunk_size=chunk_size)
    return hmac.compare_digest(result.sha256,expected_sha256.lower()) and (expected_size is None or result.size==expected_size)

def digest_bytes(data,*,maximum=10485760):
    from io import BytesIO
    if not isinstance(data,bytes): raise TypeError("Expected bytes")
    return digest_stream(BytesIO(data),maximum=maximum)

def digest_file(path,*,maximum=10485760,chunk_size=65536):
    with open(path,"rb") as stream:
        return digest_stream(stream,maximum=maximum,chunk_size=chunk_size)

def digest_document(result):
    import re
    if not isinstance(result,StreamDigest) or type(result.size) is not int or result.size<0 or not isinstance(result.sha256,str) or not re.fullmatch(r"[a-f0-9]{64}",result.sha256): raise ValueError("Invalid digest")
    return {"size":result.size,"sha256":result.sha256}

def digest_from_document(row):
    if not isinstance(row,dict) or set(row)!={"size","sha256"}: raise ValueError("Invalid digest document")
    result=StreamDigest(**row)
    digest_document(result)
    return result

def digest_matches(left,right):
    import hmac
    a,b=map(digest_document,(left,right))
    return a["size"]==b["size"] and hmac.compare_digest(a["sha256"],b["sha256"])

def require_stream_digest(stream,expected,*,maximum=10485760,chunk_size=65536):
    if not digest_matches(digest_stream(stream,maximum=maximum,chunk_size=chunk_size),expected): raise ValueError("Stream integrity mismatch")
    return expected

def digest_chunks(chunks,*,maximum=10485760,max_chunks=100000):
    if type(maximum) is not int or maximum<0 or type(max_chunks) is not int or max_chunks<1: raise ValueError("Invalid limits")
    h=hashlib.sha256();size=0
    for i,chunk in enumerate(chunks):
        if i>=max_chunks or not isinstance(chunk,bytes) or size+len(chunk)>maximum: raise ValueError("Invalid chunk or limit")
        h.update(chunk);size+=len(chunk)
    return StreamDigest(size,h.hexdigest())

def digest_file_inventory(paths,*,maximum_files=100,maximum_bytes=10485760):
    from itertools import islice
    from os import fspath
    if type(maximum_files) is not int or not 1<=maximum_files<=1000 or type(maximum_bytes) is not int or maximum_bytes<0: raise ValueError("Invalid budget")
    paths=tuple(islice(paths,maximum_files+1))
    if len(paths)>maximum_files: raise ValueError("Too many files")
    result={};remaining=maximum_bytes
    for path in paths:
        key=fspath(path)
        if key in result: raise ValueError("Duplicate file")
        row=digest_file(path,maximum=remaining);remaining-=row.size;result[key]=row
    return result

def digest_inventory_documents(rows):
    if not isinstance(rows,dict) or len(rows)>1000 or any(not isinstance(k,str) for k in rows): raise ValueError("Invalid inventory")
    return {k:digest_document(v) for k,v in rows.items()}

def digest_inventory_changes(before,after):
    a,b=map(digest_inventory_documents,(before,after))
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}


async def digest_async_chunks(chunks,*,maximum=10485760,max_chunks=100000):
    """Digest an async binary iterable without buffering its contents."""
    if type(maximum) is not int or maximum<0 or type(max_chunks) is not int or not 1<=max_chunks<=1000000:
        raise ValueError("Invalid limits")
    digest=hashlib.sha256()
    size=count=0
    async for chunk in chunks:
        count+=1
        if count>max_chunks or not isinstance(chunk,bytes) or size+len(chunk)>maximum:
            raise ValueError("Invalid chunk or limit")
        digest.update(chunk)
        size+=len(chunk)
    return StreamDigest(size,digest.hexdigest())


async def require_async_stream_digest(chunks,expected,**limits):
    digest_document(expected)
    result=await digest_async_chunks(chunks,**limits)
    if not digest_matches(result,expected):
        raise ValueError("Stream integrity mismatch")
    return result
