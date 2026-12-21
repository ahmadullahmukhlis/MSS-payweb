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
    for chunk in bounded_chunks(chunks,max_bytes=expected,max_chunks=1000000):
        size+=len(chunk);yield chunk
    if size!=expected:raise ValueError("Stream length mismatch")

def split_chunks(chunks,*,chunk_size,max_bytes):
    if type(chunk_size) is not int or chunk_size<1:raise ValueError("Invalid chunk size")
    for chunk in bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
        for start in range(0,len(chunk),chunk_size):yield chunk[start:start+chunk_size]

def bounded_chunk_count(chunks,*,max_bytes,max_chunks):
    if type(max_chunks) is not int or max_chunks<1:raise ValueError("Invalid chunk budget")
    for index,chunk in enumerate(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=max_chunks)):
        if index>=max_chunks:raise ValueError("Chunk count exceeded")
        yield chunk

def observed_chunks(chunks,record,*,max_bytes):
    if not callable(record):raise TypeError("Observer required")
    total=0
    for chunk in bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
        total+=len(chunk);record(total);yield chunk

async def async_stream_manifest(chunks,*,max_bytes):
    import hashlib
    digest=hashlib.sha256();size=count=0
    async for chunk in bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
        size+=len(chunk);count+=1;digest.update(chunk)
    return {"bytes":size,"chunks":count,"sha256":digest.hexdigest()}

def coalesce_chunks(chunks,*,chunk_size,max_bytes):
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576: raise ValueError('Invalid chunk size')
    buffer=bytearray()
    for chunk in bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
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
    for chunk in bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
        digest.update(chunk);yield chunk
    if not hmac.compare_digest(digest.hexdigest(),expected): raise ValueError('Digest mismatch')

def collect_verified(chunks,expected,*,max_bytes):
    return b''.join(require_digest(chunks,expected,max_bytes=max_bytes))

def write_chunks(stream,chunks,*,max_bytes):
    total=0
    for chunk in bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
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
    for chunk in bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
        if pos<end and pos+len(chunk)>start: yield chunk[max(0,start-pos):end-pos]
        pos+=len(chunk)

def stream_response(chunks,*,max_bytes,media_type='application/octet-stream'):
    from starlette.responses import StreamingResponse
    _budget(max_bytes,None)
    return StreamingResponse(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000),media_type=media_type,headers={'Cache-Control':'no-store'})

async def async_require_length(chunks,*,expected,max_bytes):
    if type(expected) is not int or not 0<=expected<=validate_budget(max_bytes): raise ValueError('Invalid expected length')
    size=0
    async for chunk in bounded_async_chunks(chunks,max_bytes=expected,max_chunks=1000000):
        size+=len(chunk);yield chunk
    if size!=expected: raise ValueError('Stream length mismatch')

async def async_require_digest(chunks,expected,*,max_bytes):
    import hashlib,hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected): raise ValueError('Invalid SHA256')
    h=hashlib.sha256()
    async for chunk in bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
        h.update(chunk);yield chunk
    if not hmac.compare_digest(h.hexdigest(),expected): raise ValueError('Digest mismatch')

async def async_collect_verified(chunks,expected,*,max_bytes):
    body=bytearray()
    async for chunk in async_require_digest(chunks,expected,max_bytes=max_bytes): body.extend(chunk)
    return bytes(body)

async def async_nonempty_chunks(chunks,*,max_bytes):
    async for chunk in bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
        if chunk: yield chunk

async def async_coalesce_chunks(chunks,*,chunk_size,max_bytes):
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576: raise ValueError('Invalid chunk size')
    buffer=bytearray()
    async for chunk in bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
        for offset in range(0,len(chunk),chunk_size):
            buffer.extend(chunk[offset:offset+chunk_size])
            if len(buffer)>=chunk_size: yield bytes(buffer[:chunk_size]);del buffer[:chunk_size]
    if buffer: yield bytes(buffer)

async def async_slice_chunks(chunks,start,end,*,max_bytes):
    if type(start) is not int or type(end) is not int or not 0<=start<=end: raise ValueError('Invalid slice')
    pos=0
    async for chunk in bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
        if pos<end and pos+len(chunk)>start: yield chunk[max(0,start-pos):end-pos]
        pos+=len(chunk)

async def async_observed_chunks(chunks,record,*,max_bytes):
    import inspect
    if not callable(record): raise TypeError('Expected observer')
    total=0
    async for chunk in bounded_async_chunks(chunks,max_bytes=max_bytes,max_chunks=1000000):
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
