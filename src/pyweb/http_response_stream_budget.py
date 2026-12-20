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
