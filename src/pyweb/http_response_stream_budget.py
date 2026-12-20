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

