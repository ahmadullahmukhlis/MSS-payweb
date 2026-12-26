from contextlib import closing, aclosing

def _budget(max_bytes,max_chunks):
    if type(max_bytes) is not int or max_bytes<0 or (max_chunks is not None and (type(max_chunks) is not int or max_chunks<1)):raise ValueError("Invalid stream budget")

def bounded_chunks(chunks,*,max_bytes,max_chunks=None):
    _budget(max_bytes,max_chunks)
    total=0
    iterator=iter(chunks)
    try:
        for count,chunk in enumerate(iterator,1):
            if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
            total+=len(chunk)
            if total>max_bytes or (max_chunks is not None and count>max_chunks):raise ValueError("Stream budget exceeded")
            yield chunk
    finally:
        close=getattr(iterator,"close",None)
        if callable(close):close()

async def bounded_async_chunks(chunks,*,max_bytes,max_chunks=None):
    _budget(max_bytes,max_chunks)
    total=count=0
    iterator=aiter(chunks)
    try:
        async for chunk in iterator:
            count+=1
            if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
            total+=len(chunk)
            if total>max_bytes or (max_chunks is not None and count>max_chunks):raise ValueError("Stream budget exceeded")
            yield chunk
    finally:
        close=getattr(iterator,"aclose",None)
        if callable(close):await close()

def validate_budget(max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte budget")
    return max_bytes

def remaining_bytes(consumed,max_bytes):
    if type(consumed) is not int or consumed<0:raise ValueError("Invalid consumed bytes")
    return max(0,validate_budget(max_bytes)-consumed)

def collect_chunks(chunks,*,max_bytes):
    return b"".join(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000))

async def collect_async_chunks(chunks,*,max_bytes):
    body=bytearray()
    async for chunk in bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):body.extend(chunk)
    return bytes(body)

def stream_manifest(chunks,*,max_bytes):
    import hashlib
    digest=hashlib.sha256();size=count=0
    for chunk in bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
        size+=len(chunk);count+=1;digest.update(chunk)
    return {"bytes":size,"chunks":count,"sha256":digest.hexdigest()}

def require_length(chunks,*,expected,max_bytes):
    if type(expected) is not int or not 0<=expected<=validate_budget(max_bytes):raise ValueError("Invalid expected length")
    size=0
    with closing(bounded_chunks(chunks,max_bytes=expected,max_chunks=1000000)) as source:
        for chunk in source:
            size+=len(chunk);yield chunk
    if size!=expected:raise ValueError("Stream length mismatch")

def split_chunks(chunks,*,chunk_size,max_bytes):
    if type(chunk_size) is not int or chunk_size<1:raise ValueError("Invalid chunk size")
    with closing(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000)) as source:
        for chunk in source:
            for start in range(0,len(chunk),chunk_size):yield chunk[start:start+chunk_size]

def bounded_chunk_count(chunks,*,max_bytes,max_chunks):
    if type(max_chunks) is not int or max_chunks<1:raise ValueError("Invalid chunk budget")
    for index,chunk in enumerate(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=max_chunks)):
        if index>=max_chunks:raise ValueError("Chunk count exceeded")
        yield chunk

def observed_chunks(chunks,record,*,max_bytes):
    if not callable(record):raise TypeError("Observer required")
    total=0
    with closing(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000)) as source:
        for chunk in source:
            from .orm_tools import sync_call
            total+=len(chunk);sync_call(record,total);yield chunk

async def async_stream_manifest(chunks,*,max_bytes):
    import hashlib
    digest=hashlib.sha256();size=count=0
    async for chunk in bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
        size+=len(chunk);count+=1;digest.update(chunk)
    return {"bytes":size,"chunks":count,"sha256":digest.hexdigest()}

def coalesce_chunks(chunks,*,chunk_size,max_bytes):
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576: raise ValueError('Invalid chunk size')
    buffer=bytearray()
    with closing(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000)) as source:
        for chunk in source:
            for start in range(0,len(chunk),chunk_size):
                buffer.extend(chunk[start:start+chunk_size])
                if len(buffer)>=chunk_size: yield bytes(buffer[:chunk_size]);del buffer[:chunk_size]
    if buffer: yield bytes(buffer)

def nonempty_chunks(chunks,*,max_bytes):
    yield from (c for c in bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000) if c)

def require_digest(chunks,expected,*,max_bytes):
    import hashlib,hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected): raise ValueError('Invalid SHA256')
    digest=hashlib.sha256()
    with closing(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000)) as source:
        for chunk in source:
            digest.update(chunk);yield chunk
    if not hmac.compare_digest(digest.hexdigest(),expected): raise ValueError('Digest mismatch')

def collect_verified(chunks,expected,*,max_bytes):
    return b''.join(require_digest(chunks,expected,max_bytes=max_bytes))

def write_chunks(stream,chunks,*,max_bytes):
    total=0
    with closing(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000)) as source:
        for chunk in source:
            if stream.write(chunk)!=len(chunk): raise OSError('Incomplete stream write')
            total+=len(chunk)
    return total

def read_chunks(stream,*,chunk_size=65536,max_bytes):
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576: raise ValueError('Invalid chunk size')
    def source():
        while True:
            chunk=stream.read(chunk_size)
            if not isinstance(chunk,bytes) or len(chunk)>chunk_size: raise TypeError('Invalid stream read')
            if not chunk: return
            yield chunk
    yield from bounded_chunks(source(),max_bytes=max_bytes,max_chunks=1000000)

def text_chunks(values,*,max_bytes):
    def source():
        for value in values:
            if not isinstance(value,str): raise TypeError('Expected text')
            yield value.encode('utf-8')
    yield from bounded_chunks(source(),max_bytes=max_bytes,max_chunks=1000000)

def ndjson_chunks(values,*,max_bytes):
    from .json_serialization import dumps
    yield from text_chunks((dumps(v)+'\n' for v in values),max_bytes=max_bytes)

def slice_chunks(chunks,start,end,*,max_bytes):
    if type(start) is not int or type(end) is not int or not 0<=start<=end: raise ValueError('Invalid byte slice')
    pos=0
    with closing(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000)) as source:
        for chunk in source:
            if pos<end and pos+len(chunk)>start: yield chunk[max(0,start-pos):end-pos]
            pos+=len(chunk)

def stream_response(chunks,*,max_bytes,media_type='application/octet-stream'):
    from starlette.responses import StreamingResponse
    _budget(max_bytes,None)
    return StreamingResponse(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000),media_type=media_type,headers={'Cache-Control':'no-store'})

async def async_require_length(chunks,*,expected,max_bytes):
    if type(expected) is not int or not 0<=expected<=validate_budget(max_bytes): raise ValueError('Invalid expected length')
    size=0
    async with aclosing(bounded_async_chunks(chunks,max_bytes=expected,max_chunks=1000000)) as source:
        async for chunk in source:
            size+=len(chunk);yield chunk
    if size!=expected: raise ValueError('Stream length mismatch')

async def async_require_digest(chunks,expected,*,max_bytes):
    import hashlib,hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected): raise ValueError('Invalid SHA256')
    h=hashlib.sha256()
    async with aclosing(bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000)) as source:
        async for chunk in source:
            h.update(chunk);yield chunk
    if not hmac.compare_digest(h.hexdigest(),expected): raise ValueError('Digest mismatch')

async def async_collect_verified(chunks,expected,*,max_bytes):
    body=bytearray()
    async for chunk in async_require_digest(chunks,expected,max_bytes=max_bytes): body.extend(chunk)
    return bytes(body)

async def async_nonempty_chunks(chunks,*,max_bytes):
    async with aclosing(bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000)) as source:
        async for chunk in source:
            if chunk: yield chunk

async def async_coalesce_chunks(chunks,*,chunk_size,max_bytes):
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576: raise ValueError('Invalid chunk size')
    buffer=bytearray()
    async with aclosing(bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000)) as source:
        async for chunk in source:
            for offset in range(0,len(chunk),chunk_size):
                buffer.extend(chunk[offset:offset+chunk_size])
                if len(buffer)>=chunk_size: yield bytes(buffer[:chunk_size]);del buffer[:chunk_size]
    if buffer: yield bytes(buffer)

async def async_slice_chunks(chunks,start,end,*,max_bytes):
    if type(start) is not int or type(end) is not int or not 0<=start<=end: raise ValueError('Invalid slice')
    pos=0
    async with aclosing(bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000)) as source:
        async for chunk in source:
            if pos<end and pos+len(chunk)>start: yield chunk[max(0,start-pos):end-pos]
            pos+=len(chunk)

async def async_observed_chunks(chunks,record,*,max_bytes):
    import inspect
    if not callable(record): raise TypeError('Expected observer')
    total=0
    async with aclosing(bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000)) as source:
        async for chunk in source:
            total+=len(chunk);result=record(total)
            if inspect.isawaitable(result): await result
            yield chunk

async def async_write_verified(stream,chunks,expected,*,max_bytes):
    import inspect
    from tempfile import SpooledTemporaryFile
    with SpooledTemporaryFile(max_size=1048576,mode='w+b') as stage:
        total=0
        async for chunk in async_require_digest(chunks,expected,max_bytes=max_bytes): stage.write(chunk);total+=len(chunk)
        stage.seek(0)
        for chunk in iter(lambda:stage.read(65536),b''):
            written=stream.write(chunk)
            if inspect.isawaitable(written): written=await written
            if written!=len(chunk): raise OSError('Incomplete write')
    return total

def async_stream_response(chunks,*,max_bytes,media_type='application/octet-stream'):
    from starlette.responses import StreamingResponse
    _budget(max_bytes,1000000)
    return StreamingResponse(bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000),media_type=media_type,headers={'Cache-Control':'no-store'})

async def async_verified_response(chunks,expected,*,max_bytes,media_type='application/octet-stream'):
    from starlette.responses import Response
    body=await async_collect_verified(chunks,expected,max_bytes=max_bytes)
    return Response(body,media_type=media_type,headers={'Cache-Control':'no-store'})

def stream_spool_limit(value):
    if type(value) is not int or not 1<=value<=16777216:raise ValueError("Invalid spool limit")
    return value

def stream_expected_manifest(expected,*,max_bytes):
    import re
    if not isinstance(expected,dict) or set(expected)!={"bytes","sha256"} or type(expected["bytes"]) is not int or not 0<=expected["bytes"]<=validate_budget(max_bytes) or not isinstance(expected["sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",expected["sha256"]):raise ValueError("Invalid manifest")
    return dict(expected)

def stream_stage(chunks,expected,*,max_bytes,spool_limit=1048576):
    from tempfile import SpooledTemporaryFile
    expected=stream_expected_manifest(expected,max_bytes=max_bytes)
    spool=SpooledTemporaryFile(max_size=stream_spool_limit(spool_limit),mode="w+b")
    try:
        total=write_chunks(spool,require_digest(chunks,expected["sha256"],max_bytes=expected["bytes"]),max_bytes=expected["bytes"])
        if total!=expected["bytes"]:raise ValueError("Stream length mismatch")
        spool.seek(0);return spool
    except BaseException:
        spool.close();raise

def stream_owned_chunks(spool,*,chunk_size=65536,max_bytes):
    try:yield from read_chunks(spool,chunk_size=chunk_size,max_bytes=max_bytes)
    finally:spool.close()

def stream_manifest_headers(expected,*,max_bytes):
    import base64
    row=stream_expected_manifest(expected,max_bytes=max_bytes)
    return {"Content-Length":str(row["bytes"]),"Content-Digest":"sha-256=:"+base64.b64encode(bytes.fromhex(row["sha256"])).decode()+":","Cache-Control":"no-store"}

def stream_verified_spooled_response(chunks,expected,*,max_bytes,spool_limit=1048576,media_type="application/octet-stream"):
    from starlette.responses import StreamingResponse
    from starlette.background import BackgroundTask
    headers=stream_manifest_headers(expected,max_bytes=max_bytes)
    spool=stream_stage(chunks,expected,max_bytes=max_bytes,spool_limit=spool_limit)
    try:return StreamingResponse(stream_owned_chunks(spool,max_bytes=expected["bytes"]),media_type=media_type,headers=headers,background=BackgroundTask(spool.close))
    except BaseException:
        spool.close();raise

async def stream_async_stage(chunks,expected,*,max_bytes,spool_limit=1048576):
    from tempfile import SpooledTemporaryFile
    row=stream_expected_manifest(expected,max_bytes=max_bytes)
    spool=SpooledTemporaryFile(max_size=stream_spool_limit(spool_limit),mode="w+b")
    try:
        total=0
        async for chunk in async_require_digest(chunks,row["sha256"],max_bytes=row["bytes"]):
            spool.write(chunk);total+=len(chunk)
        if total!=row["bytes"]:raise ValueError("Stream length mismatch")
        spool.seek(0);return spool
    except BaseException:
        spool.close();raise

async def stream_async_spooled_response(chunks,expected,*,max_bytes,spool_limit=1048576,media_type="application/octet-stream"):
    from starlette.responses import StreamingResponse
    from starlette.background import BackgroundTask
    headers=stream_manifest_headers(expected,max_bytes=max_bytes)
    spool=await stream_async_stage(chunks,expected,max_bytes=max_bytes,spool_limit=spool_limit)
    try:return StreamingResponse(stream_owned_chunks(spool,max_bytes=expected["bytes"]),media_type=media_type,headers=headers,background=BackgroundTask(spool.close))
    except BaseException:
        spool.close();raise

def stream_manifest_matches(chunks,expected,*,max_bytes):
    import hmac
    row=stream_expected_manifest(expected,max_bytes=max_bytes);actual=stream_manifest(chunks,max_bytes=max_bytes)
    return actual["bytes"]==row["bytes"] and hmac.compare_digest(actual["sha256"],row["sha256"])

def stream_require_manifest(chunks,expected,*,max_bytes):
    if not stream_manifest_matches(chunks,expected,max_bytes=max_bytes):raise ValueError("Stream manifest mismatch")
    return dict(expected)

def spool_policy(max_bytes,*,memory_bytes=1048576,chunk_size=65536):
    _budget(max_bytes,None)
    if type(memory_bytes) is not int or not 1<=memory_bytes<=16777216 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid spool policy")
    return {"max_bytes":max_bytes,"memory_bytes":memory_bytes,"chunk_size":chunk_size}

def spool_stream(chunks,policy,*,expected=None):
    from tempfile import SpooledTemporaryFile
    policy=spool_policy(**policy);stage=SpooledTemporaryFile(max_size=policy["memory_bytes"],mode="w+b")
    try:
        source=bounded_chunks(chunks,max_bytes=policy["max_bytes"],max_chunks=1000000) if expected is None else require_digest(chunks,expected,max_bytes=policy["max_bytes"])
        for chunk in source:stage.write(chunk)
        stage.seek(0);return stage
    except BaseException:
        stage.close();raise

def spool_size(stage):
    position=stage.tell()
    try:
        stage.seek(0,2);return stage.tell()
    finally:stage.seek(position)

def spool_iter(stage,*,chunk_size=65536):
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid chunk size")
    try:
        stage.seek(0)
        yield from iter(lambda:stage.read(chunk_size),b"")
    finally:stage.close()

def spool_headers(stage):
    return {"Content-Length":str(spool_size(stage)),"Cache-Control":"no-store"}

def spool_response(chunks,policy,*,expected=None,media_type='application/octet-stream'):
    from starlette.responses import StreamingResponse
    from starlette.background import BackgroundTask
    policy=spool_policy(**policy);stage=spool_stream(chunks,policy,expected=expected)
    try:return StreamingResponse(spool_iter(stage,chunk_size=policy["chunk_size"]),media_type=media_type,headers=spool_headers(stage),background=BackgroundTask(stage.close))
    except BaseException:stage.close();raise

async def async_spool_stream(chunks,policy,*,expected=None):
    from tempfile import SpooledTemporaryFile
    policy=spool_policy(**policy);stage=SpooledTemporaryFile(max_size=policy["memory_bytes"],mode="w+b")
    try:
        source=bounded_async_chunks(chunks,max_bytes=policy["max_bytes"],max_chunks=1000000) if expected is None else async_require_digest(chunks,expected,max_bytes=policy["max_bytes"])
        async for chunk in source:stage.write(chunk)
        stage.seek(0);return stage
    except BaseException:stage.close();raise

async def async_spool_response(chunks,policy,*,expected=None,media_type='application/octet-stream'):
    from starlette.responses import StreamingResponse
    from starlette.background import BackgroundTask
    policy=spool_policy(**policy);stage=await async_spool_stream(chunks,policy,expected=expected)
    try:return StreamingResponse(spool_iter(stage,chunk_size=policy["chunk_size"]),media_type=media_type,headers=spool_headers(stage),background=BackgroundTask(stage.close))
    except BaseException:stage.close();raise

def spool_manifest(stage):
    position=stage.tell()
    try:
        stage.seek(0);return stream_manifest(iter(lambda:stage.read(65536),b""),max_bytes=spool_size(stage))
    finally:stage.seek(position)

def spool_verified_response(chunks,policy,expected,*,media_type='application/octet-stream'):
    if expected is None:raise ValueError('Expected digest required')
    return spool_response(chunks,policy,expected=expected,media_type=media_type)
